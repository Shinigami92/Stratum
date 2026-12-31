#include "UI/StratumMenuPages.h"

#include "Core/StratumBenchmarkRun.h"
#include "Core/StratumGraphics.h"
#include "Core/StratumRayTracing.h"
#include "Core/StratumUserSettings.h"
#include "Dev/StratumPlaytest.h"
#include "Internationalization/Culture.h"
#include "Internationalization/Internationalization.h"
#include "UI/StratumKeyBindings.h"
#include "UI/StratumMenuModel.h"
#include "UI/StratumVideoMode.h"
#include "World/StratumSound.h"

#define LOCTEXT_NAMESPACE "StratumMenu"

namespace StratumMenuPages
{
	/** Right end of the frame limit. Stands for no limit, which the engine calls 0. */
	constexpr double NoLimit = 250.0;

	// --- Text for values ---

	static FText Whole(double Value) { return FText::AsNumber(FMath::RoundToInt32(Value)); }

	/** Shows that 0 is the middle. */
	static FText Signed(double Value)
	{
		FNumberFormattingOptions Options;
		Options.AlwaysSign = FMath::RoundToInt32(Value) != 0;
		return FText::AsNumber(FMath::RoundToInt32(Value), &Options);
	}

	static FText SignedParts(double Value)
	{
		FNumberFormattingOptions Options;
		Options.AlwaysSign = !FMath::IsNearlyZero(Value, 0.001);
		Options.MaximumFractionalDigits = 2;
		return FText::AsNumber(FMath::IsNearlyZero(Value, 0.001) ? 0.0 : Value, &Options);
	}

	static FText Percent(double Value) { return FText::AsPercent(FMath::RoundToDouble(Value) / 100.0); }
	static FText Degrees(double Value) { return FText::Format(LOCTEXT("Degrees", "{0}\u00B0"), Whole(Value)); }

	static FText Detail(double Value)
	{
		switch (static_cast<EStratumDetail>(FMath::RoundToInt32(Value)))
		{
		case EStratumDetail::Low:		return LOCTEXT("DetailLow", "Low");
		case EStratumDetail::Medium:	return LOCTEXT("DetailMedium", "Medium");
		case EStratumDetail::VeryHigh:	return LOCTEXT("DetailVeryHigh", "Very high");
		default:						return LOCTEXT("DetailHigh", "High");
		}
	}

	static double Level(EStratumDetail Detail) { return static_cast<double>(Detail); }

	// --- Lines ---

	/** Reads and writes one field of the player settings. Scale turns it into the number that the player sees. */
	template <typename T>
	void Connect(FStratumMenuEntry& Entry, T UStratumUserSettings::* Field, T Default, double Scale = 1.0)
	{
		Entry.Get = [Field, Scale] { return static_cast<double>(UStratumUserSettings::Get()->*Field) * Scale; };
		Entry.Set = [Field, Scale](double Value) { UStratumUserSettings::Get()->*Field = static_cast<T>(Value / Scale); };
		Entry.Default = static_cast<double>(Default) * Scale;
	}

	/** The same for picture and volumes, of which screen and headset each have their own set. */
	template <typename S, typename T>
	void Connect(FStratumMenuEntry& Entry, S UStratumUserSettings::* Set, T S::* Field, T Default, double Scale = 1.0)
	{
		Entry.Get = [Set, Field, Scale] { return static_cast<double>((UStratumUserSettings::Get()->*Set).*Field) * Scale; };
		Entry.Set = [Set, Field, Scale](double Value) { (UStratumUserSettings::Get()->*Set).*Field = static_cast<T>(Value / Scale); };
		Entry.Default = static_cast<double>(Default) * Scale;
	}

	class FPage
	{
	public:
		explicit FPage(FStratumMenuModel& InModel) : Model(InModel) {}

		TArray<FStratumMenuEntry> Lines;
		FStratumMenuModel& Model;

		FStratumMenuEntry& Line(EStratumMenuKind Kind, const FText& Label)
		{
			FStratumMenuEntry& Entry = Lines.AddDefaulted_GetRef();
			Entry.Kind = Kind;
			Entry.Label = Label;
			return Entry;
		}

		void Heading(const FText& Label) { Line(EStratumMenuKind::Heading, Label); }
		void Note(const FText& Text) { Line(EStratumMenuKind::Note, Text); }
		void Fact(const FText& Label, const FText& Value) { Line(EStratumMenuKind::Fact, Label).Fact = Value; }

		FStratumMenuEntry& Action(const TCHAR* Name, const FText& Label, const TAttribute<FText>& Help, TFunction<void()> Run, const FText& Confirm = FText::GetEmpty())
		{
			FStratumMenuEntry& Entry = Line(EStratumMenuKind::Action, Label);
			Entry.Name = Name;
			Entry.Help = Help;
			Entry.Run = MoveTemp(Run);
			Entry.Confirm = Confirm;
			return Entry;
		}

		FStratumMenuEntry& Choice(const TCHAR* Name, const FText& Label, const FText& Help, TArray<double> Values, TFunction<FText(double)> Format)
		{
			FStratumMenuEntry& Entry = Line(EStratumMenuKind::Choice, Label);
			Entry.Name = Name;
			Entry.Help = Help;
			// Two values, or some without an order, have no end to stop at.
			Entry.bWraps = Values.Num() == 2;
			Entry.Values = MoveTemp(Values);
			Entry.Format = MoveTemp(Format);
			return Entry;
		}

		FStratumMenuEntry& Toggle(const TCHAR* Name, const FText& Label, const FText& Help)
		{
			FStratumMenuEntry& Entry = Line(EStratumMenuKind::Toggle, Label);
			Entry.Name = Name;
			Entry.Help = Help;
			Entry.Values = { 0.0, 1.0 };
			Entry.Format = [](double Value) { return Value > 0.0 ? LOCTEXT("On", "On") : LOCTEXT("Off", "Off"); };
			return Entry;
		}

		FStratumMenuEntry& Slider(const TCHAR* Name, const FText& Label, const FText& Help, double Min, double Max, double KeyStep, double DragStep, TFunction<FText(double)> Format)
		{
			FStratumMenuEntry& Entry = Line(EStratumMenuKind::Slider, Label);
			Entry.Name = Name;
			Entry.Help = Help;
			Entry.Min = Min;
			Entry.Max = Max;
			Entry.KeyStep = KeyStep;
			Entry.DragStep = DragStep;
			Entry.Format = MoveTemp(Format);
			return Entry;
		}

		void Defaults()
		{
			Heading(FText::GetEmpty());
			Action(TEXT("Defaults"), LOCTEXT("Defaults", "Back to defaults"), LOCTEXT("DefaultsHelp", "Sets everything on this page back to how it was at the first start."),
				[Owner = &Model]
				{
					Owner->SetDefaults();
					const FStratumMenuEntry* Entry = Owner->GetSelectedEntry();
					if (Entry && Owner->GetActions().Changed)
					{
						Owner->GetActions().Changed(*Entry);
					}
				},
				LOCTEXT("DefaultsConfirm", "Set this page back? Press again"));
		}

		FText Time() const
		{
			const int32 Seconds = FMath::RoundToInt32(Model.GetFacts().PlayTime);
			return FText::FromString(FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60));
		}

		/** Also for pages that are only to read, because every page needs a line to select. */
		void Continue()
		{
			Action(TEXT("Continue"), LOCTEXT("Continue", "Continue"), LOCTEXT("ContinueHelp", "Back to the game. Settings are saved when the menu closes."), Model.GetActions().Continue);
		}

		void BackToLight()
		{
			FStratumMenuEntry& Entry = Action(TEXT("BackToLight"), LOCTEXT("BackToLight", "Back to the last light"),
				LOCTEXT("BackToLightHelp", "Brings you back to the last light you reached. Everything you moved stays as it is."),
				Model.GetActions().BackToLight, LOCTEXT("BackToLightConfirm", "Go back there? Press again"));
			Entry.IsIdle = [bNone = !Model.GetFacts().bHasLight] { return bNone; };
			Entry.WhyIdle = LOCTEXT("BackToLightWhy", "You have not reached a light yet.");
		}

		void StartOverAndQuit()
		{
			Action(TEXT("StartOver"), LOCTEXT("StartOver", "Start over"), LOCTEXT("StartOverHelp", "Begins again at the first corridor. Asks first, and keeps the game you play now."),
				[Owner = &Model] { Owner->AskStartOver(); });
			if (Model.GetFacts().bHasEarlierGame)
			{
				Action(TEXT("BringBack"), LOCTEXT("BringBack", "Bring back the game from before"),
					FText::Format(LOCTEXT("BringBackHelp", "You started over. The game from before, {0} long, is still there."), FStratumMenuModel::GetTimeText(Model.GetFacts().EarlierPlayTime)),
					[Owner = &Model] { Owner->AskBringBack(); });
			}
			Action(TEXT("Quit"), LOCTEXT("Quit", "Quit"), Model.GetFacts().bHasLight ? LOCTEXT("QuitHelp", "Leaves the game. Progress is saved by itself. You go on from the last light you reached.")
				: LOCTEXT("QuitHelpNoLight", "Leaves the game. You have not reached a light yet, so the next start begins at the first corridor."),
				Model.GetActions().Quit, LOCTEXT("QuitConfirm", "Leave the game? Press again"));
		}

		void LargeText(bool UStratumUserSettings::* Field)
		{
			Connect(Choice(TEXT("MenuText"), LOCTEXT("MenuText", "Menu text"), LOCTEXT("MenuTextHelp", "Large is easier to read from a couch."),
				{ 0.0, 1.0 }, [](double Value) { return Value > 0.0 ? LOCTEXT("TextLarge", "Large") : LOCTEXT("TextNormal", "Normal"); }), Field, StratumDefaults::bLargeText);
		}

		/** A few options at once. Stands above them, and shows Own once one of them was changed alone. */
		template <typename T>
		FStratumMenuEntry& Together(const TCHAR* Name, const FText& Label, const FText& Help, T Own, T Default, TFunction<FText(double)> Format)
		{
			TArray<double> Values;
			for (int32 Index = 0; Index < static_cast<int32>(Own); ++Index)
			{
				Values.Add(Index);
			}
			FStratumMenuEntry& Entry = Choice(Name, Label, Help, MoveTemp(Values), [Own, Format = MoveTemp(Format)](double Value)
			{
				return FMath::RoundToInt32(Value) == static_cast<int32>(Own) ? LOCTEXT("OwnMix", "Own") : Format(Value);
			});
			Entry.Default = static_cast<double>(Default);
			return Entry;
		}

		void General();
		void Display();
		void Graphics();
		FStratumMenuEntry& Brightness(FStratumPicture UStratumUserSettings::* Picture);
		void Exposure(FStratumPicture UStratumUserSettings::* Picture);
		void HDR(FStratumPicture UStratumUserSettings::* Picture);
		void HDRLevels(FStratumPicture UStratumUserSettings::* Picture);
		void TestPictures();
		void RayTracing();
		void Benchmark();
		void Gameplay();
		/** What makes the player run. */
		FStratumMenuEntry& Running();
		void Controls();
		void Sound();
		void Comfort();
		void About();
		void Ending();
	};

	void FPage::General()
	{
		Continue();
		BackToLight();
		StartOverAndQuit();
		if (Model.GetFacts().bSaveFailed)
		{
			Note(LOCTEXT("SaveFailed", "Your progress could not be saved. Is the disk full? The game tries again as soon as you reach a light or move something."));
		}
		Heading(FText::GetEmpty());
		// Every language by its own name, or nobody finds the way back to the own one.
		FStratumMenuEntry& Language = Choice(TEXT("Language"), LOCTEXT("Language", "Language"), LOCTEXT("LanguageHelp", "For every text in the game."), {},
			[](double Value)
			{
				const FCulturePtr Culture = FInternationalization::Get().GetCulture(UStratumUserSettings::GetLanguages()[FMath::RoundToInt32(Value)]);
				return FText::AsCultureInvariant(Culture.IsValid() ? Culture->GetNativeName() : FString());
			});
		for (int32 Index = 0; Index < UStratumUserSettings::GetLanguages().Num(); ++Index)
		{
			Language.Values.Add(Index);
		}
		Language.bWraps = true;
		Language.Get = [] { return static_cast<double>(UStratumUserSettings::GetLanguage()); };
		Language.Set = [](double Value) { UStratumUserSettings::SetLanguage(FMath::RoundToInt32(Value)); };
		LargeText(Model.GetFacts().bHands ? &UStratumUserSettings::bLargeTextInVR : &UStratumUserSettings::bLargeText);
		Fact(LOCTEXT("PlayTime", "Time"), Time());
		Fact(LOCTEXT("Falls", "Falls"), FText::AsNumber(Model.GetFacts().Falls));
	}

	void FPage::Display()
	{
		const TSharedPtr<FStratumVideoMode> Video = Model.GetFacts().Video;
		if (Video.IsValid())
		{
			Heading(LOCTEXT("WindowPart", "Window"));
			// Only chosen here. Used by the action below, or every step on the way would switch the screen.
			FStratumMenuEntry& Window = Choice(TEXT("WindowMode"), LOCTEXT("WindowMode", "Mode"), LOCTEXT("WindowModeHelp", "Full screen, a borderless window as large as the desktop, or a normal window."),
				{ static_cast<double>(EWindowMode::Fullscreen), static_cast<double>(EWindowMode::WindowedFullscreen), static_cast<double>(EWindowMode::Windowed) },
				[](double Value)
				{
					switch (static_cast<EWindowMode::Type>(FMath::RoundToInt32(Value)))
					{
					case EWindowMode::Fullscreen:			return LOCTEXT("Fullscreen", "Full screen");
					case EWindowMode::WindowedFullscreen:	return LOCTEXT("Borderless", "Borderless");
					default:								return LOCTEXT("Windowed", "Window");
					}
				});
			Window.Get = [Video] { return static_cast<double>(Video->GetMode()); };
			Window.Set = [Video](double Value) { Video->SetMode(static_cast<EWindowMode::Type>(FMath::RoundToInt32(Value))); };
			const FText NotInEditor = LOCTEXT("NotInEditor", "Not in the editor, only in the game itself.");
			Window.IsIdle = [] { return !FStratumVideoMode::CanChange(); };
			Window.WhyIdle = NotInEditor;
			Window.bWraps = true;

			TArray<double> Indices;
			for (int32 Index = 0; Index < Video->GetSizes().Num(); ++Index)
			{
				Indices.Add(Index);
			}
			FStratumMenuEntry& Size = Choice(TEXT("Resolution"), LOCTEXT("Resolution", "Resolution"), LOCTEXT("ResolutionHelp", "Fewer pixels are faster and less sharp. A borderless window always uses the desktop."),
				MoveTemp(Indices), [Video](double Value)
				{
					const TArray<FIntPoint>& Sizes = Video->GetSizes();
					const FIntPoint& Shown = Sizes[FMath::Clamp(FMath::RoundToInt32(Value), 0, Sizes.Num() - 1)];
					return FText::FromString(FString::Printf(TEXT("%d x %d"), Shown.X, Shown.Y));
				});
			Size.Get = [Video] { return static_cast<double>(Video->GetSize()); };
			Size.Set = [Video](double Value) { Video->SetSize(FMath::RoundToInt32(Value)); };
			Size.IsIdle = [Video] { return !Video->HasSize() || !FStratumVideoMode::CanChange(); };
			Size.WhyIdle = FStratumVideoMode::CanChange() ? LOCTEXT("ResolutionWhy", "A borderless window always has the size of the desktop. Choose another window first.") : NotInEditor;
			Size.bWraps = false;

			FStratumMenuEntry& Use = Action(TEXT("UseVideo"), LOCTEXT("UseVideo", "Use this window and resolution"), LOCTEXT("UseVideoHelp", "Goes back by itself after 15 seconds if you don't keep it."),
				[Owner = &Model] { Owner->TryVideoMode(); });
			Use.IsIdle = [Video] { return !Video->IsChanged() || !FStratumVideoMode::CanChange(); };
			Use.WhyIdle = FStratumVideoMode::CanChange() ? LOCTEXT("UseVideoWhy", "This is what you see already. Choose another window or resolution first.") : NotInEditor;

			FStratumMenuEntry& VSync = Toggle(TEXT("VSync"), LOCTEXT("VSync", "V-Sync"), LOCTEXT("VSyncHelp", "Stops the picture from tearing. The view reacts a little later."));
			VSync.Get = [] { return UStratumUserSettings::Get()->IsVSyncEnabled() ? 1.0 : 0.0; };
			VSync.Set = [](double Value)
			{
				UStratumUserSettings::Get()->SetVSyncEnabled(Value > 0.0);
				UStratumUserSettings::Get()->ApplyNonResolutionSettings();
			};
			VSync.Default = StratumDefaults::bVSync ? 1.0 : 0.0;

			FStratumMenuEntry& Limit = Slider(TEXT("FrameLimit"), LOCTEXT("FrameLimit", "Frame limit"), LOCTEXT("FrameLimitHelp", "Pictures per second at most. A limit keeps the PC cooler and quieter."),
				30.0, NoLimit, 10.0, 1.0, [](double Value) { return Value >= NoLimit ? LOCTEXT("NoLimit", "None") : Whole(Value); });
			Limit.Get = []
			{
				const double Used = UStratumUserSettings::Get()->GetFrameRateLimit();
				return Used <= 0.0 ? NoLimit : Used;
			};
			Limit.Set = [](double Value)
			{
				UStratumUserSettings::Get()->SetFrameRateLimit(Value >= NoLimit ? 0.f : static_cast<float>(Value));
				UStratumUserSettings::Get()->ApplyNonResolutionSettings();
			};
			Limit.Default = StratumDefaults::FrameRateLimit > 0.f ? StratumDefaults::FrameRateLimit : NoLimit;
		}

		FStratumPicture UStratumUserSettings::* const Picture = &UStratumUserSettings::FlatPicture;
		Heading(LOCTEXT("PicturePart", "Picture"));
		Action(TEXT("SetBrightness"), FStratumMenuModel::GetPageName(EStratumMenuPage::Brightness), LOCTEXT("SetBrightnessHelp", "Shows two dark pictures of the game, and says what you should see in them."),
			[Owner = &Model] { Owner->ShowPage(EStratumMenuPage::Brightness); });
		FStratumMenuEntry& Bright = Brightness(Picture);
		Bright.IsIdle = &UStratumGraphics::IsShowingHDR;
		Bright.WhyIdle = LOCTEXT("GammaWhy", "Not used in HDR. There the white level sets how bright everything is.");
		Bright.bLockedWhileIdle = true;
		Exposure(Picture);
		Heading(LOCTEXT("HDRPart", "HDR"));
		HDR(Picture);
		Defaults();
	}

	void FPage::TestPictures()
	{
		FStratumPicture UStratumUserSettings::* const Picture = &UStratumUserSettings::FlatPicture;
		const bool bHDR = UStratumGraphics::IsShowingHDR();
		Heading(LOCTEXT("UpperPicture", "Upper picture"));
		Note(LOCTEXT("UpperPictureText", "You should just see the bed and the boots on the left. The corner above them stays black."));
		Heading(LOCTEXT("LowerPicture", "Lower picture"));
		Note(LOCTEXT("LowerPictureText", "The lamp is white, and the wall beside it is not washed out. The end of the corridor stays black."));
		Heading(LOCTEXT("PicturePart", "Picture"));
		if (bHDR)
		{
			HDRLevels(Picture);
		}
		else
		{
			Brightness(Picture);
		}
		Exposure(Picture);
		Defaults();
		Action(TEXT("Done"), LOCTEXT("Done", "Done"), LOCTEXT("DoneHelp", "Back to the page before."), [Owner = &Model] { Owner->Leave(); });
	}

	FStratumMenuEntry& FPage::Brightness(FStratumPicture UStratumUserSettings::* Picture)
	{
		FStratumMenuEntry& Entry = Slider(TEXT("Brightness"), LOCTEXT("Gamma", "Gamma"), LOCTEXT("GammaHelp", "Lifts dark tones and leaves lamps as they are. Dark places are meant to be dark: raise it only if you can't see the way with the lamp."),
			50.0, 150.0, 5.0, 1.0, &Percent);
		Connect(Entry, Picture, &FStratumPicture::Brightness, StratumDefaults::Brightness);
		return Entry;
	}

	void FPage::Exposure(FStratumPicture UStratumUserSettings::* Picture)
	{
		Connect(Slider(TEXT("Exposure"), LOCTEXT("Exposure", "Exposure"), LOCTEXT("ExposureHelp", "How much light there is in the whole world, lamps included. 1 less is half as bright, 0 is how it was made."),
			-1.5, 1.5, 0.25, 0.05, &SignedParts), Picture, &FStratumPicture::Exposure, StratumDefaults::Exposure);
	}

	void FPage::Graphics()
	{
		const bool bHands = Model.GetFacts().bHands;
		FStratumPicture UStratumUserSettings::* const Picture = bHands ? &UStratumUserSettings::VRPicture : &UStratumUserSettings::FlatPicture;

		Heading(LOCTEXT("DetailPart", "Detail"));
		Lines.Last().Fact = TAttribute<FText>::CreateLambda([Owner = &Model] { return Owner->GetSpeedText(); });
		FStratumMenuEntry& All = Together(TEXT("DetailLevel"), LOCTEXT("DetailLevel", "Overall"), bHands ? LOCTEXT("DetailLevelHelpHands", "Sets the four lines below at once. At the top right is how much of the time for one picture is used.")
			: StratumRayTracing::IsOn() ? LOCTEXT("DetailLevelRaysHelp", "Sets the four lines below at once. The speed is at the top right.")
			: LOCTEXT("DetailLevelHelp", "Sets the five lines below at once. Low takes about a fifth less time for a picture, most of it saved by the edges."), EStratumDetail::VeryHigh, StratumDefaults::Detail, &Detail);
		// The edges only count on the screen, and there not with ray tracing.
		const auto GetEdges = [](EStratumDetail Level) { return Level == EStratumDetail::Low ? 2 : StratumDefaults::FlatEdgeSamples; };
		All.Get = [Picture, bHands, GetEdges]
		{
			const UStratumUserSettings* Settings = UStratumUserSettings::Get();
			const EStratumDetail Now = (Settings->*Picture).GetLevel();
			return Level(bHands || StratumRayTracing::IsOn() || Settings->FlatEdgeSamples == GetEdges(Now) ? Now : EStratumDetail::VeryHigh);
		};
		All.Set = [Picture, bHands, GetEdges](double Value)
		{
			const EStratumDetail Wanted = static_cast<EStratumDetail>(FMath::RoundToInt32(Value));
			UStratumUserSettings* Settings = UStratumUserSettings::Get();
			(Settings->*Picture).SetLevel(Wanted);
			if (!bHands && Wanted < EStratumDetail::VeryHigh)
			{
				Settings->FlatEdgeSamples = GetEdges(Wanted);
			}
		};
		Connect(Choice(TEXT("Shadows"), LOCTEXT("Shadows", "Shadows"), StratumRayTracing::IsOn() ? LOCTEXT("ShadowsRaysHelp", "Of every lamp. Medium is coarser and leaves out small things, but only while soft shadows are off.")
			: LOCTEXT("ShadowsHelp", "Of your lamp and a few big lights. Medium is coarser and leaves out small things, but is hardly faster. Off is clearly faster in some places."),
			{ Level(EStratumDetail::Low), Level(EStratumDetail::Medium), Level(EStratumDetail::High) },
			[](double Value) { return Value > 0.0 ? Detail(Value) : LOCTEXT("Off", "Off"); }), Picture, &FStratumPicture::Shadows, StratumDefaults::Detail);
		Connect(Choice(TEXT("Particles"), LOCTEXT("Particles", "Mist and particles"), LOCTEXT("ParticlesHelp", "Medium has still mist. Low also leaves out dust, steam, drops and sparks. Hardly changes the speed."),
			{ Level(EStratumDetail::Low), Level(EStratumDetail::Medium), Level(EStratumDetail::High) }, &Detail),
			Picture, &FStratumPicture::Particles, StratumDefaults::Detail);
		FStratumMenuEntry& Dust = Toggle(TEXT("Dust"), LOCTEXT("Dust", "Dust in the air"), LOCTEXT("DustHelp", "Fine dust around you, different in every part of the world. Costs almost no speed. Also off while mist and particles are on low."));
		Connect(Dust, Picture, &FStratumPicture::bDust, StratumDefaults::bDust);
		Dust.IsIdle = [Picture] { return (UStratumUserSettings::Get()->*Picture).Particles == EStratumDetail::Low; };
		Dust.WhyIdle = LOCTEXT("DustWhy", "Mist and particles are on low, that leaves out the dust as well.");
		Connect(Choice(TEXT("Distance"), LOCTEXT("Distance", "Distant detail"), LOCTEXT("DistanceHelp", "How far away things keep their full shape, and walls their joints and stains. Low is only a little faster, very high a little slower. Changing it takes a moment."),
			{ Level(EStratumDetail::Low), Level(EStratumDetail::Medium), Level(EStratumDetail::High), Level(EStratumDetail::VeryHigh) }, &Detail),
			Picture, &FStratumPicture::Distance, StratumDefaults::Detail);
		if (bHands)
		{
			Heading(LOCTEXT("PicturePart", "Picture"));
			Brightness(Picture);
			Exposure(Picture);
		}
		else
		{
			FStratumMenuEntry& Edges = Choice(TEXT("Edges"), LOCTEXT("Edges", "Edge smoothing"), LOCTEXT("EdgesHelp", "More samples make outlines smoother. Costs the most on this page: 2x takes about a seventh less time for a picture than 4x, 8x about a third more."),
				{ 2.0, 4.0, 8.0 }, [](double Value) { return FText::Format(LOCTEXT("Samples", "{0}x"), Whole(Value)); });
			Connect(Edges, &UStratumUserSettings::FlatEdgeSamples, StratumDefaults::FlatEdgeSamples);
			Edges.IsIdle = [] { return StratumRayTracing::IsOn(); };
			Edges.WhyIdle = LOCTEXT("EdgesWhy", "Ray tracing smooths edges in its own way. Use the render resolution to trade sharpness for speed.");
			Edges.bLockedWhileIdle = true;
			Heading(LOCTEXT("ViewPart", "View"));
			Connect(Slider(TEXT("FieldOfView"), LOCTEXT("FieldOfView", "Field of view"), LOCTEXT("FieldOfViewHelp", "How much fits between the left and the right edge of the screen."),
				StratumDefaults::MinFieldOfView, StratumDefaults::MaxFieldOfView, 1.0, 1.0, &Degrees), &UStratumUserSettings::FieldOfView, StratumDefaults::FieldOfView);
			Heading(LOCTEXT("RayTracingPart", "Ray tracing"));
			RayTracing();
		}
		if (bHands)
		{
			// Shown all the same, or players look for them.
			Heading(LOCTEXT("ScreenPart", "Only on the screen"));
			const auto Without = [this](const TCHAR* Name, const FText& Label, const FText& Why)
			{
				FStratumMenuEntry& Entry = Toggle(Name, Label, Why);
				Entry.Get = [] { return 0.0; };
				Entry.Set = [](double) {};
				Entry.IsIdle = [] { return true; };
				Entry.WhyIdle = Why;
				Entry.bLockedWhileIdle = true;
			};
			Without(TEXT("HDR"), LOCTEXT("HDR", "HDR"), LOCTEXT("HDROnScreen", "Only on the screen."));
			Without(TEXT("RayTracing"), LOCTEXT("RayTracing", "Ray tracing"), LOCTEXT("RayTracingOnScreen", "Only on the screen. In a headset every picture has to be ready in 11 milliseconds, that leaves no time for it."));
			Note(LOCTEXT("HeadsetResolution", "Resolution and refresh rate of the headset are set in SteamVR."));
		}
		Heading(LOCTEXT("SpeedPart", "Speed of this PC"));
		Action(TEXT("Benchmark"), FStratumMenuModel::GetPageName(EStratumMenuPage::Benchmark), LOCTEXT("BenchmarkHelp", "Measures how fast the game runs with these settings, in rooms made for it."),
			[Owner = &Model] { Owner->ShowPage(EStratumMenuPage::Benchmark); });
		Defaults();
	}

	/** Why this window can't show HDR. */
	static FText GetNoHDR()
	{
		return GIsEditor ? LOCTEXT("HDRNotInEditor", "Not in the editor, only in the game itself.")
			: LOCTEXT("HDRWhy", "The monitor this window is on shows no HDR right now. If it can, turn HDR on for it in the display settings of Windows.");
	}

	void FPage::HDR(FStratumPicture UStratumUserSettings::* Picture)
	{
		FStratumMenuEntry& Use = Toggle(TEXT("HDR"), LOCTEXT("HDR", "HDR"), LOCTEXT("HDRHelp", "Lamps shine brighter than white, and dark places keep more shades. For monitors that can show it."));
		Connect(Use, Picture, &FStratumPicture::bHDR, StratumDefaults::bHDR);
		Use.IsIdle = [] { return !UStratumGraphics::CanUseHDR(); };
		Use.WhyIdle = GetNoHDR();
		Use.bLockedWhileIdle = true;
		HDRLevels(Picture);
	}

	void FPage::HDRLevels(FStratumPicture UStratumUserSettings::* Picture)
	{
		const auto Nits = [](double Value) { return FText::Format(LOCTEXT("Nits", "{0} nits"), Whole(Value)); };
		// The window can be moved to another monitor while this page is open.
		const TAttribute<FText> Off = TAttribute<FText>::CreateLambda([] { return UStratumGraphics::CanUseHDR() ? LOCTEXT("HDROff", "Only used in HDR. Turn HDR on first.") : GetNoHDR(); });
		const auto IsOff = [] { return !UStratumGraphics::IsShowingHDR(); };

		FStratumMenuEntry& White = Slider(TEXT("HDRWhite"), LOCTEXT("HDRWhite", "White level"), LOCTEXT("HDRWhiteHelp", "How bright a white sheet of paper is, and with it the whole picture. Dark rooms need less, bright ones more."),
			80.0, 1000.0, 1.0, 1.0, Nits);
		Connect(White, Picture, &FStratumPicture::HDRWhite, StratumDefaults::HDRWhite);
		White.IsIdle = IsOff;
		White.WhyIdle = Off;
		White.bLockedWhileIdle = true;

		// The left end stands for what the monitor says about itself.
		constexpr double Own = 350.0;
		FStratumMenuEntry& Peak = Slider(TEXT("HDRPeak"), LOCTEXT("HDRPeak", "Peak brightness"), LOCTEXT("HDRPeakHelp", "The brightest that lamps may get. Leave it to the monitor, unless they look like flat white spots."),
			Own, 2000.0, 1.0, 1.0, [Nits](double Value) { return Value <= Own ? LOCTEXT("HDRPeakOwn", "Monitor") : Nits(Value); });
		Peak.Get = [Picture]
		{
			const double Value = (UStratumUserSettings::Get()->*Picture).HDRPeak;
			return Value <= 0.0 ? Own : Value;
		};
		Peak.Set = [Picture](double Value) { (UStratumUserSettings::Get()->*Picture).HDRPeak = Value <= Own ? 0.f : static_cast<float>(Value); };
		Peak.Default = StratumDefaults::HDRPeak > 0.f ? StratumDefaults::HDRPeak : Own;
		Peak.IsIdle = IsOff;
		Peak.WhyIdle = Off;
		Peak.bLockedWhileIdle = true;
	}

	void FPage::RayTracing()
	{
		const bool bOn = StratumRayTracing::IsOn();
		const FText Reason = StratumRayTracing::WhyNot();
		FStratumMenuEntry& Switch = Action(TEXT("RayTracing"), bOn ? LOCTEXT("RayTracingOff", "Turn ray tracing off") : LOCTEXT("RayTracingOn", "Turn ray tracing on"),
			bOn ? LOCTEXT("RayTracingOffHelp", "Back to the faster picture. The game restarts.")
				: LOCTEXT("RayTracingOnHelp", "Shadows from everything, and light that comes back from walls. For strong graphics cards. The game restarts."),
			[Owner = &Model, bOn] { Owner->AskRayTracing(!bOn); });
		Switch.IsIdle = [bStuck = !Reason.IsEmpty()] { return bStuck; };
		Switch.WhyIdle = Reason;

		const auto OnlyWithRays = [](FStratumMenuEntry& Entry)
		{
			Entry.IsIdle = [] { return !StratumRayTracing::IsOn(); };
			Entry.WhyIdle = LOCTEXT("RenderScaleWhy", "Only used with ray tracing.");
			Entry.bLockedWhileIdle = true;
		};
		FStratumMenuEntry& Rays = Choice(TEXT("RayDetail"), LOCTEXT("RayDetail", "Light and reflections"), LOCTEXT("RayDetailHelp", "Medium is about a quarter faster and looks nearly the same. Low is faster still, and dark corners get less exact."),
			{ Level(EStratumDetail::Low), Level(EStratumDetail::Medium), Level(EStratumDetail::High) }, &Detail);
		Connect(Rays, &UStratumUserSettings::RayDetail, StratumDefaults::RayDetail);
		OnlyWithRays(Rays);

		FStratumMenuEntry& Soft = Toggle(TEXT("SoftShadows"), LOCTEXT("SoftShadows", "Soft shadows"), LOCTEXT("SoftShadowsHelp", "Edges get softer the farther a shadow falls. Off, they are sharp everywhere."));
		Connect(Soft, &UStratumUserSettings::bSoftShadows, StratumDefaults::bSoftShadows);
		OnlyWithRays(Soft);

		FStratumMenuEntry& Scale = Slider(TEXT("RenderScale"), LOCTEXT("RenderScale", "Render resolution"), LOCTEXT("RenderScaleHelp", "Less is much faster and a little softer. The missing pixels are made up from earlier pictures."),
			50.0, 100.0, 5.0, 1.0, &Percent);
		Connect(Scale, &UStratumUserSettings::RenderScale, StratumDefaults::RenderScale);
		OnlyWithRays(Scale);
	}

	// --- Benchmark ---

	static FText Decimal(double Value)
	{
		FNumberFormattingOptions Options;
		Options.MinimumFractionalDigits = Options.MaximumFractionalDigits = 1;
		return FText::AsNumber(Value, &Options);
	}

	static FText Rate(double Milliseconds) { return Whole(1000.0 / FMath::Max(Milliseconds, 0.01)); }

	/** The value, and behind it the one of the run before. */
	static FText WithBefore(const FStratumBenchmarks& Runs, TFunction<FText(const FStratumBenchmarkResult&)> Format)
	{
		return Runs.Before.IsSet() ? FText::Format(LOCTEXT("WithBefore", "{0}   (before: {1})"), Format(Runs.Last), Format(Runs.Before)) : Format(Runs.Last);
	}

	/** In every room, or it would not say much about the slowest place of the game. */
	static FText GetVerdict(const FStratumBenchmarks& Runs)
	{
		const float Goal = 1000.f / FMath::Max(Runs.Goal, 1);
		return Runs.Last.GetSlowest(&FStratumBenchmarkPart::Nearly) <= Goal ? LOCTEXT("GoalReached", "Reached")
			: Runs.Last.GetSlowest(&FStratumBenchmarkPart::Most) <= Goal ? LOCTEXT("GoalNearly", "Reached, with short dips")
			: Runs.Last.GetSlowest(&FStratumBenchmarkPart::Average) <= Goal ? LOCTEXT("GoalAverage", "Only on average")
			: LOCTEXT("GoalMissed", "Not reached");
	}

	void FPage::Benchmark()
	{
		const bool bHands = Model.GetFacts().bHands;
		const bool bHere = Model.GetFacts().bBenchmark;
		FStratumBenchmarks UStratumUserSettings::* const Field = bHands ? &UStratumUserSettings::VRBenchmarks : &UStratumUserSettings::FlatBenchmarks;
		const FStratumBenchmarks& Runs = UStratumUserSettings::Get()->*Field;

		Action(TEXT("RunBenchmark"), Runs.Last.IsSet() ? LOCTEXT("BenchmarkAgain", "Measure again") : LOCTEXT("BenchmarkStart", "Start"),
			bHere ? LOCTEXT("BenchmarkRunHelp", "About a minute. Change something on the other pages before, and the result shows what it brings.")
				: LOCTEXT("BenchmarkStartHelp", "About a minute on a flight through four rooms. The game goes on from your last light afterwards."),
			Model.GetActions().Benchmark, bHands ? LOCTEXT("BenchmarkConfirmHands", "The view will not follow your head. Press again")
				: bHere ? FText::GetEmpty() : LOCTEXT("BenchmarkConfirm", "Leave this place for it? Press again"));
		if (bHands)
		{
			// Nowhere else does the view of a headset move by itself, so it has to be read before, and not only by whoever looks for help
			Note(LOCTEXT("BenchmarkWarning", "Careful: the view flies along a fixed path and does not follow your head. Turning around does nothing until it is over. That can make you feel sick, so sit down or keep the headset dark. The menu button stops it."));
			Connect(Toggle(TEXT("DarkBenchmark"), LOCTEXT("DarkBenchmark", "Keep the headset dark"), LOCTEXT("DarkBenchmarkHelp", "Shows nothing while it measures. The pictures are drawn all the same, so the result does not change.")),
				&UStratumUserSettings::bDarkBenchmark, false);
		}
		if (bHere)
		{
			Action(TEXT("LeaveBenchmark"), LOCTEXT("LeaveBenchmark", "Back to the game"), LOCTEXT("LeaveBenchmarkHelp", "Goes on from the last light you reached."), Model.GetActions().Continue);
		}
		Connect(Choice(TEXT("BenchmarkGoal"), LOCTEXT("BenchmarkGoal", "Goal"), bHands ? LOCTEXT("BenchmarkGoalHands", "The refresh rate of your headset. Below it, pictures are missing and everything seems to shake.")
			: LOCTEXT("BenchmarkGoalHelp", "How many pictures per second you would like to have. Only for the result, it limits nothing."),
			bHands ? TArray<double>{ 72.0, 80.0, 90.0, 120.0, 144.0 } : TArray<double>{ 30.0, 60.0, 90.0, 120.0, 144.0, 165.0, 240.0 },
			[](double Value) { return FText::Format(LOCTEXT("Rate", "{0} fps"), Whole(Value)); }), Field, &FStratumBenchmarks::Goal, FStratumBenchmarks::DefaultGoal);

		Heading(LOCTEXT("BenchmarkResult", "Result"));
		if (!Runs.Last.IsSet())
		{
			Note(LOCTEXT("BenchmarkNone", "Not measured yet. The heaviest of the rooms is a little more work than the hardest place of the game, so whoever reaches the goal here has some headroom. The result stays on this PC."));
			return;
		}
		const FStratumBenchmarkResult& Last = Runs.Last;
		const EStratumDetail Level = static_cast<EStratumDetail>(Last.Detail);
		Lines.Last().Fact = FText::Format(Last.bRayTracing ? LOCTEXT("BenchmarkRays", "{0} x {1}, {2}, ray tracing") : LOCTEXT("BenchmarkSettings", "{0} x {1}, {2}"),
			FText::AsNumber(Last.Width, &FNumberFormattingOptions::DefaultNoGrouping()), FText::AsNumber(Last.Height, &FNumberFormattingOptions::DefaultNoGrouping()),
			Level == EStratumDetail::VeryHigh ? LOCTEXT("OwnMix", "Own") : Detail(Last.Detail));
		Line(EStratumMenuKind::Fact, LOCTEXT("BenchmarkVerdict", "Goal in the slowest room")).Fact = TAttribute<FText>::CreateLambda([Field] { return GetVerdict(UStratumUserSettings::Get()->*Field); });
		if (bHands)
		{
			Fact(LOCTEXT("BenchmarkWork", "Work for one picture"), WithBefore(Runs, [](const FStratumBenchmarkResult& Run) { return FText::Format(LOCTEXT("Milliseconds", "{0} ms"), Decimal(Run.All.Average)); }));
			Fact(LOCTEXT("BenchmarkMissed", "Missed pictures"), WithBefore(Runs, [](const FStratumBenchmarkResult& Run) { return FText::Format(LOCTEXT("MissedOf", "{0} of {1}"), Run.Missed, Run.All.Pictures + Run.Missed); }));
		}
		else
		{
			Fact(LOCTEXT("BenchmarkAverage", "Average"), WithBefore(Runs, [](const FStratumBenchmarkResult& Run) { return FText::Format(LOCTEXT("Rate", "{0} fps"), Rate(Run.All.Average)); }));
		}
		// In words, because not everybody knows what p95 is, and with the short form, because the others look for it
		Fact(LOCTEXT("BenchmarkMost", "95 of 100 pictures (p95)"), WithBefore(Runs, [](const FStratumBenchmarkResult& Run) { return FText::Format(LOCTEXT("Below", "below {0} ms"), Decimal(Run.All.Most)); }));
		Fact(LOCTEXT("BenchmarkNearly", "99 of 100 pictures (p99)"), WithBefore(Runs, [](const FStratumBenchmarkResult& Run) { return FText::Format(LOCTEXT("Below", "below {0} ms"), Decimal(Run.All.Nearly)); }));
		const bool bCard = Last.All.Card >= Last.All.Processor;
		// Not every build and driver tells both
		if (Last.All.Card > 0.f && Last.All.Processor > 0.f)
		{
			Fact(LOCTEXT("BenchmarkLimit", "Limit"), FText::Format(bCard ? LOCTEXT("LimitCard", "Graphics card, {0} ms (processor: {1})") : LOCTEXT("LimitProcessor", "Processor, {1} ms (graphics card: {0})"),
				Decimal(Last.All.Card), Decimal(Last.All.Processor)));
		}

		Heading(LOCTEXT("BenchmarkRooms", "Rooms"));
		Lines.Last().Fact = LOCTEXT("BenchmarkRoomsWhat", "average, p99");
		for (const FStratumBenchmarkPart& Room : Last.Rooms)
		{
			Fact(UStratumBenchmarkRun::GetRoomName(Room.Room), bHands ? FText::Format(LOCTEXT("RoomWork", "{0} ms, {1} ms"), Decimal(Room.Average), Decimal(Room.Nearly))
				: FText::Format(LOCTEXT("RoomRate", "{0} fps, {1} ms"), Rate(Room.Average), Decimal(Room.Nearly)));
		}
	}

	void FPage::Gameplay()
	{
		if (Model.GetFacts().bHands)
		{
			Connect(Choice(TEXT("LampHand"), LOCTEXT("LampHand", "Lamp in"), LOCTEXT("LampHandHelp", "Taking the lamp over with the other hand changes this as well."),
				{ 0.0, 1.0 }, [](double Value) { return Value > 0.0 ? LOCTEXT("LampLeft", "Left hand") : LOCTEXT("LampRight", "Right hand"); }),
				&UStratumUserSettings::bLampInLeftHand, StratumDefaults::bLampInLeftHand);
			Connect(Slider(TEXT("LampAngle"), LOCTEXT("LampAngle", "Lamp angle"), LOCTEXT("LampAngleHelp", "Tilts the light up or down, until it points where your hand does."),
				-40.0, 40.0, 4.0, 1.0, [](double Value) { return FText::Format(LOCTEXT("Degrees", "{0}\u00B0"), Signed(Value)); }),
				&UStratumUserSettings::LampAngle, StratumDefaults::LampAngle);
			Connect(Toggle(TEXT("Body"), LOCTEXT("Body", "Visible body"), LOCTEXT("BodyHelp", "Arms and legs are guessed from your head and hands, so they can look wrong.")),
				&UStratumUserSettings::bBodyInVR, StratumDefaults::bBodyInVR);
		}
		else
		{
			Connect(Slider(TEXT("MouseSensitivity"), LOCTEXT("MouseSensitivity", "Mouse sensitivity"), LOCTEXT("MouseSensitivityHelp", "How far the view turns when you move the mouse."),
				10.0, 500.0, 10.0, 1.0, &Percent), &UStratumUserSettings::MouseSpeed, StratumDefaults::MouseSpeed, 100.0);
			Connect(Slider(TEXT("StickSensitivity"), LOCTEXT("StickSensitivity", "Stick sensitivity"), LOCTEXT("StickSensitivityHelp", "How fast the view turns with the right stick of the gamepad."),
				5.0, 300.0, 5.0, 1.0, &Percent), &UStratumUserSettings::StickSensitivity, StratumDefaults::StickSensitivity, 100.0);
			Connect(Toggle(TEXT("InvertLook"), LOCTEXT("InvertLook", "Invert up and down"), LOCTEXT("InvertLookHelp", "Pulling the mouse or the stick back looks up.")),
				&UStratumUserSettings::bInvertLook, StratumDefaults::bInvertLook);
			Connect(Toggle(TEXT("ShowHints"), LOCTEXT("ShowHints", "Show what can be used"), LOCTEXT("ShowHintsHelp", "A bright edge around the button or lever in front of you, and the key for it.")),
				&UStratumUserSettings::bShowHints, StratumDefaults::bShowHints);
			Running();
			Connect(Toggle(TEXT("CalmRides"), LOCTEXT("CalmRides", "Calm rides"), LOCTEXT("CalmRidesHelp", "Darkens the edge of the view on fast rides. Helps against dizziness.")),
				&UStratumUserSettings::bCalmRides, StratumDefaults::bCalmRides);
		}
		Defaults();
	}

	FStratumMenuEntry& FPage::Running()
	{
		TArray<double> Styles = { static_cast<double>(EStratumRunStyle::Hold), static_cast<double>(EStratumRunStyle::Toggle), static_cast<double>(EStratumRunStyle::Always) };
		if (Model.GetFacts().bHands)
		{
			// The right stick of a gamepad looks around.
			Styles.Add(static_cast<double>(EStratumRunStyle::RightStick));
		}
		FStratumMenuEntry& Entry = Choice(TEXT("RunStyle"), LOCTEXT("RunStyle", "Running"), FText::GetEmpty(), Styles, [](double Value)
		{
			switch (static_cast<EStratumRunStyle>(FMath::RoundToInt32(Value)))
			{
			case EStratumRunStyle::Toggle:		return LOCTEXT("RunToggle", "On and off");
			case EStratumRunStyle::Always:		return LOCTEXT("RunAlways", "Always");
			case EStratumRunStyle::RightStick:	return LOCTEXT("RunStick", "Right stick");
			default:							return LOCTEXT("RunHold", "While held");
			}
		});
		EStratumRunStyle UStratumUserSettings::* const Field = Model.GetFacts().bHands ? &UStratumUserSettings::VRRunStyle : &UStratumUserSettings::FlatRunStyle;
		Connect(Entry, Field, Model.GetFacts().bHands ? StratumDefaults::VRRunStyle : StratumDefaults::FlatRunStyle);
		Entry.bWraps = true;
		// Every one of them on its own, also while the list is open: together they would be too long to read.
		Entry.Help = TAttribute<FText>::CreateLambda([Owner = &Model, Styles, Field]
		{
			const int32 Pointed = Owner->IsListOpen() ? Owner->GetListSelected() : INDEX_NONE;
			switch (Styles.IsValidIndex(Pointed) ? static_cast<EStratumRunStyle>(FMath::RoundToInt32(Styles[Pointed])) : UStratumUserSettings::Get()->*Field)
			{
			case EStratumRunStyle::Toggle:		return LOCTEXT("RunToggleHelp", "One press of the sprint button and you run. Another press or standing still ends it.");
			case EStratumRunStyle::Always:		return LOCTEXT("RunAlwaysHelp", "You run without pressing anything. Hold the sprint button to walk.");
			case EStratumRunStyle::RightStick:	return LOCTEXT("RunStickHelp", "You run while you push the right stick forward. To the sides it still turns you.");
			default:							return LOCTEXT("RunHoldHelp", "You run for as long as you hold the sprint button.");
			}
		});
		return Entry;
	}

	void FPage::Controls()
	{
		if (Model.GetFacts().bHands)
		{
			const EStratumRunStyle Style = UStratumUserSettings::Get()->VRRunStyle;
			// Has to match Tools/Editor/create_input.py. The names fit Quest-style controllers and the Steam Frame:
			// there B, X and Y all do the same, and the menu button is called View.
			Continue();
			Heading(LOCTEXT("LeftHand", "Left controller"));
			Fact(LOCTEXT("Walk", "Walk, or aim a teleport"), LOCTEXT("Stick", "Stick"));
			if (Style != EStratumRunStyle::RightStick)
			{
				Fact(Style == EStratumRunStyle::Always ? LOCTEXT("SlowHands", "Walk instead of running") : LOCTEXT("SprintHands", "Sprint"),
					Style == EStratumRunStyle::Toggle ? LOCTEXT("StickPress", "Press the stick") : LOCTEXT("StickHold", "Hold the stick down"));
			}
			Fact(LOCTEXT("MenuHands", "This menu"), LOCTEXT("ButtonMenu", "Menu or View"));
			Heading(LOCTEXT("RightHand", "Right controller"));
			Fact(LOCTEXT("TurnHands", "Turn"), LOCTEXT("Stick", "Stick"));
			if (Style == EStratumRunStyle::RightStick)
			{
				Fact(LOCTEXT("SprintHands", "Sprint"), LOCTEXT("StickForward", "Push the stick forward"));
			}
			Fact(LOCTEXT("ScrollHands", "Scroll this menu"), LOCTEXT("StickUpDown", "Stick up and down"));
			Fact(LOCTEXT("JumpHands", "Jump, let go of a ladder"), LOCTEXT("ButtonA", "A"));
			Fact(LOCTEXT("LampHands", "Lamp, once found"), LOCTEXT("ButtonB", "B"));
			Heading(LOCTEXT("BothHands", "Both"));
			Fact(LOCTEXT("UseHands", "Use, take, pull"), LOCTEXT("Trigger", "Trigger or grip"));
			Fact(LOCTEXT("CarryHands", "Carry something loose"), LOCTEXT("CarryHandsHow", "Hold it, let go to throw"));
			Fact(LOCTEXT("AimHands", "Aim a teleport, if chosen"), LOCTEXT("AimHandsHow", "Hold the trigger"));
			Fact(LOCTEXT("PassLamp", "Lamp to the other hand"), LOCTEXT("PassLampHow", "Take it over"));
			Fact(LOCTEXT("ClimbHands", "Climb"), LOCTEXT("Rungs", "Grab the rungs"));
			Note(LOCTEXT("HandsNote", "Other buttons can be chosen in SteamVR, under controller bindings."));
			return;
		}

		const TSharedPtr<FStratumKeyBindings> Keys = Model.GetFacts().Keys;
		if (!Keys.IsValid() || !Keys->IsAvailable())
		{
			Continue();
			Note(LOCTEXT("NoKeys", "The keys can't be shown or changed right now."));
			return;
		}
		for (const FStratumKeyRow& Row : FStratumKeyBindings::GetRows())
		{
			FStratumMenuEntry& Entry = Line(EStratumMenuKind::Keys, Row.Label);
			Entry.Name = Row.Keyboard;
			Entry.Help = TAttribute<FText>::CreateLambda([Owner = &Model]
			{
				return Owner->GetDevice() == EStratumMenuDevice::Gamepad ? LOCTEXT("KeysHelpPad", "Press A to choose another key or button. Left and right switch between keyboard and gamepad.")
					: LOCTEXT("KeysHelp", "Press Enter or click to choose another key. Left and right switch between keyboard and gamepad.");
			});
			Entry.Keyboard = Row.Keyboard;
			Entry.Gamepad = Row.Gamepad;
		}
		Note(LOCTEXT("FixedKeys", "Always: look with the mouse or the right stick, walk with the left stick, open this menu with Esc. Hold the key for Use to carry something loose, turn and let go to throw it."));
		Defaults();
	}

	void FPage::Sound()
	{
		const bool bHands = Model.GetFacts().bHands;
		const UStratumUserSettings::FVolumesField Volumes = bHands ? &UStratumUserSettings::VRVolumes : &UStratumUserSettings::FlatVolumes;
		const auto Volume = [this, Volumes](const TCHAR* Name, const FText& Label, const FText& Help, float FStratumVolumes::* Field, float Default)
		{
			FStratumMenuEntry& Entry = Slider(Name, Label, Help, 0.0, 100.0, 5.0, 1.0, &Percent);
			Connect(Entry, Volumes, Field, Default, 100.0);
			Entry.Set = [Store = Entry.Set](double Value)
			{
				Store(Value);
				UStratumUserSettings::Get()->ApplyVolumes();
			};
		};
		Volume(TEXT("MasterVolume"), LOCTEXT("MasterVolume", "Everything"), LOCTEXT("MasterVolumeHelp", "The whole game. The other three are a part of this."),
			&FStratumVolumes::Master, StratumDefaults::MasterVolume);
		Volume(TEXT("EffectsVolume"), LOCTEXT("EffectsVolume", "Effects"), LOCTEXT("EffectsVolumeHelp", "Steps, doors, levers and machines."),
			&FStratumVolumes::Effects, StratumDefaults::CategoryVolume);
		Volume(TEXT("SurroundingsVolume"), LOCTEXT("SurroundingsVolume", "Surroundings"), LOCTEXT("SurroundingsVolumeHelp", "Wind, hum and metal far away."),
			&FStratumVolumes::Surroundings, StratumDefaults::CategoryVolume);
		Volume(TEXT("MusicVolume"), LOCTEXT("MusicVolume", "Music"), LOCTEXT("MusicVolumeHelp", "It is rare, and only plays at a few places."),
			&FStratumVolumes::Music, StratumDefaults::CategoryVolume);
		Note(bHands ? LOCTEXT("VolumesHands", "Only for the headset. The screen has volumes of its own.") : LOCTEXT("VolumesScreen", "Only for the screen. The headset has volumes of its own."));
		Defaults();
	}

	void FPage::Comfort()
	{
		FStratumMenuEntry& Style = Together(TEXT("MoveStyle"), LOCTEXT("MoveStyle", "How to move"), LOCTEXT("MoveStyleHelp", "Calm: teleport, steps, dark edges. Normal: walking, steps. Free: walking, smooth turning. Own: put together below."),
			EStratumMoveStyle::Own, EStratumMoveStyle::Normal, [](double Value)
			{
				switch (static_cast<EStratumMoveStyle>(FMath::RoundToInt32(Value)))
				{
				case EStratumMoveStyle::Calm:	return LOCTEXT("MoveCalm", "Calm");
				case EStratumMoveStyle::Free:	return LOCTEXT("MoveFree", "Free");
				default:						return LOCTEXT("MoveNormal", "Normal");
				}
			});
		Style.Get = [] { return static_cast<double>(UStratumUserSettings::Get()->GetMoveStyle()); };
		Style.Set = [](double Value) { UStratumUserSettings::Get()->SetMoveStyle(static_cast<EStratumMoveStyle>(FMath::RoundToInt32(Value))); };

		Connect(Choice(TEXT("Movement"), LOCTEXT("Movement", "Movement"), LOCTEXT("MovementHelp", "Teleport is easier on the stomach than walking with the stick. Aim with the left stick or hold a trigger."),
			{ 0.0, 1.0 }, [](double Value) { return Value > 0.0 ? LOCTEXT("Teleport", "Teleport") : LOCTEXT("Smooth", "Smooth"); }),
			&UStratumUserSettings::bTeleportMovement, StratumDefaults::bTeleportMovement);

		FStratumMenuEntry& Direction = Choice(TEXT("WalkDirection"), LOCTEXT("WalkDirection", "Walk towards"), LOCTEXT("WalkDirectionHelp", "Where you look, where your left hand points, or where you looked when you started to walk."),
			{ static_cast<double>(EStratumWalkDirection::Head), static_cast<double>(EStratumWalkDirection::Hand), static_cast<double>(EStratumWalkDirection::Kept) },
			[](double Value)
			{
				switch (static_cast<EStratumWalkDirection>(FMath::RoundToInt32(Value)))
				{
				case EStratumWalkDirection::Hand:	return LOCTEXT("WalkHand", "Left hand");
				case EStratumWalkDirection::Kept:	return LOCTEXT("WalkKept", "First look");
				default:							return LOCTEXT("WalkHead", "View");
				}
			});
		Connect(Direction, &UStratumUserSettings::WalkDirection, StratumDefaults::WalkDirection);
		Direction.bWraps = true;
		Direction.IsIdle = [] { return UStratumUserSettings::Get()->bTeleportMovement; };
		Direction.WhyIdle = LOCTEXT("OnlyWalking", "Only used for walking. You move by teleport at the moment.");

		FStratumMenuEntry& Straight = Slider(TEXT("DeadZone"), LOCTEXT("DeadZone", "Stick dead zone"), LOCTEXT("DeadZoneHelp", "This many degrees beside straight ahead still walk straight ahead. At 0 you walk exactly where you push."),
			0.0, StratumDefaults::MaxStraightAngle, 1.0, 1.0, &Degrees);
		Connect(Straight, &UStratumUserSettings::StraightAngle, StratumDefaults::StraightAngle);
		Straight.IsIdle = [] { return UStratumUserSettings::Get()->bTeleportMovement; };
		Straight.WhyIdle = LOCTEXT("OnlyWalking", "Only used for walking. You move by teleport at the moment.");
		FStratumMenuEntry& Run = Running();
		Run.IsIdle = [] { return UStratumUserSettings::Get()->bTeleportMovement; };
		Run.WhyIdle = LOCTEXT("OnlyWalking", "Only used for walking. You move by teleport at the moment.");
		Connect(Choice(TEXT("Turning"), LOCTEXT("Turning", "Turning"), LOCTEXT("TurningHelp", "In steps is easier on the stomach. You can always turn yourself."),
			{ 1.0, 0.0 }, [](double Value) { return Value > 0.0 ? LOCTEXT("Steps", "In steps") : LOCTEXT("Smooth", "Smooth"); }),
			&UStratumUserSettings::bSnapTurn, StratumDefaults::bSnapTurn);

		FStratumMenuEntry& Angle = Choice(TEXT("SnapAngle"), LOCTEXT("SnapAngle", "Step size"), LOCTEXT("SnapAngleHelp", "How far one push of the stick turns you. Only for turning in steps."),
			{ 15.0, 30.0, 45.0, 60.0, 90.0 }, &Degrees);
		Connect(Angle, &UStratumUserSettings::SnapTurnDegrees, StratumDefaults::SnapTurnDegrees);
		Angle.IsIdle = [] { return !UStratumUserSettings::Get()->bSnapTurn; };
		Angle.WhyIdle = LOCTEXT("SnapAngleWhy", "Only used for turning in steps. You turn smoothly at the moment.");

		FStratumMenuEntry& Speed = Slider(TEXT("TurnSpeed"), LOCTEXT("TurnSpeed", "Turning speed"), LOCTEXT("TurnSpeedHelp", "Degrees per second. Only for smooth turning."),
			40.0, 240.0, 10.0, 1.0, [](double Value) { return FText::Format(LOCTEXT("DegreesPerSecond", "{0}\u00B0/s"), Whole(Value)); });
		Connect(Speed, &UStratumUserSettings::SmoothTurnDegreesPerSecond, StratumDefaults::SmoothTurnDegreesPerSecond);
		Speed.IsIdle = [] { return UStratumUserSettings::Get()->bSnapTurn; };
		Speed.WhyIdle = LOCTEXT("TurnSpeedWhy", "Only used for smooth turning. You turn in steps at the moment.");

		FStratumMenuEntry& Vignette = Choice(TEXT("Vignette"), LOCTEXT("Vignette", "Dark edges"), LOCTEXT("VignetteHelp", "Darkens the edge of the view. Helps against dizziness while moving."),
			{ static_cast<double>(EStratumVignette::Off), static_cast<double>(EStratumVignette::WhileMoving), static_cast<double>(EStratumVignette::Always) },
			[](double Value)
			{
				switch (static_cast<EStratumVignette>(FMath::RoundToInt32(Value)))
				{
				case EStratumVignette::WhileMoving:	return LOCTEXT("WhileMoving", "While moving");
				case EStratumVignette::Always:		return LOCTEXT("Always", "Always");
				default:							return LOCTEXT("Off", "Off");
				}
			});
		Connect(Vignette, &UStratumUserSettings::Vignette, StratumDefaults::Vignette);
		Vignette.bWraps = true;
		Connect(Toggle(TEXT("CalmRides"), LOCTEXT("CalmRides", "Calm rides"), LOCTEXT("CalmRidesHelp", "Darkens the edge of the view on fast rides. Helps against dizziness.")),
			&UStratumUserSettings::bCalmRides, StratumDefaults::bCalmRides);

		Connect(Slider(TEXT("Height"), LOCTEXT("Height", "Height"), LOCTEXT("HeightHelp", "Raises or lowers you, for example to stand in the game while you sit."),
			-60.0, 60.0, 6.0, 1.0, [](double Value) { return FText::Format(LOCTEXT("Centimeters", "{0} cm"), Signed(Value)); }),
			&UStratumUserSettings::HeightOffset, StratumDefaults::HeightOffset);
		Defaults();
	}

	void FPage::About()
	{
		// Names and addresses are the same in every language
		Heading(LOCTEXT("AboutGame", "Stratum"));
		Fact(LOCTEXT("AboutAddress", "Download, source code, bug reports"), FText::AsCultureInvariant(TEXT("github.com/Shinigami92/Stratum")));
		TArray<FString> Version;
		Stratum::GetVersion().ParseIntoArrayWS(Version);
		// Name and the short form of the commit
		Fact(LOCTEXT("AboutVersion", "Version"), FText::AsCultureInvariant(Version.Num() > 1 ? Version[0] + TEXT(" ") + Version[1].Left(8) : FString()));
		Heading(LOCTEXT("Credits", "Credits"));
		Fact(LOCTEXT("CreditsIdeas", "Ideas, creative direction, playtests"), FText::AsCultureInvariant(TEXT("Shinigami92 aka Christopher Quadflieg")));
		Fact(LOCTEXT("CreditsBuilt", "Code, world, sounds, music"), FText::AsCultureInvariant(TEXT("Claude Opus 5.6")));
		Fact(LOCTEXT("CreditsCat", "Random keys on the keyboard during VR playtests"), LOCTEXT("CreditsCatName", "Kami the cat"));
		Fact(LOCTEXT("CreditsFont", "Typeface"), FText::AsCultureInvariant(TEXT("Barlow, Jeremy Tribby (SIL Open Font License)")));
		Heading(FText::GetEmpty());
		Continue();
	}

	void FPage::Ending()
	{
		if (!Model.GetFacts().Note.IsEmpty())
		{
			Note(Model.GetFacts().Note);
		}
		Note(LOCTEXT("EndingMore", "Everything you opened stays open. Thank you for playing."));
		Heading(LOCTEXT("EndingFacts", "This time"));
		Fact(LOCTEXT("PlayTime", "Time"), Time());
		Fact(LOCTEXT("Falls", "Falls"), FText::AsNumber(Model.GetFacts().Falls));
		Heading(FText::GetEmpty());
		Action(TEXT("KeepExploring"), LOCTEXT("KeepExploring", "Keep exploring"), FText::GetEmpty(), Model.GetActions().Continue, LOCTEXT("KeepExploringConfirm", "Back to the game? Press again"));
		StartOverAndQuit();
	}

	TArray<FStratumMenuEntry> Make(EStratumMenuPage Page, FStratumMenuModel& Model)
	{
		FPage Content(Model);
		switch (Page)
		{
		case EStratumMenuPage::Display:		Content.Display(); break;
		case EStratumMenuPage::Graphics:	Content.Graphics(); break;
		case EStratumMenuPage::Gameplay:	Content.Gameplay(); break;
		case EStratumMenuPage::Controls:	Content.Controls(); break;
		case EStratumMenuPage::Sound:		Content.Sound(); break;
		case EStratumMenuPage::Comfort:		Content.Comfort(); break;
		case EStratumMenuPage::About:		Content.About(); break;
		case EStratumMenuPage::Brightness:	Content.TestPictures(); break;
		case EStratumMenuPage::Benchmark:	Content.Benchmark(); break;
		case EStratumMenuPage::Ending:		Content.Ending(); break;
		default:							Content.General(); break;
		}
		return MoveTemp(Content.Lines);
	}
}

#undef LOCTEXT_NAMESPACE
