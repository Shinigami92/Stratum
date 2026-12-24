#!/bin/bash
# Route, checks and more at the same time (Git Bash), about 2 minutes: Tools/run_all_tests.sh <label> [route checks menu save shaft]
# Game time runs in fixed steps, so the load does not change the results. Prints failures and one line per run.
cd "$(dirname "$0")/.."
label="$1"; shift
for test in ${*:-route checks}; do
	case $test in
		route) Tools/run_route.sh "$label" Tools/demo_route.txt ;;
		checks) Tools/run_route.sh "${label}C" Tools/demo_checks.txt ;;
		menu) Tools/run_menu_test.sh ;;
		save) Tools/run_save_check.sh ;;
		shaft) MAP=L_Shaft PARTS=0 PAWNS=Flat Tools/run_route.sh "${label}Shaft" Tools/shaft_checks.txt ;;
	esac > "Saved/RouteTests/${label}_$test.log" 2>&1 &
done
wait
for test in ${*:-route checks}; do echo "--- $test"; grep -E "FAIL|RESULT|Error|Warning|no new report|exit code [^0]|finished|==" "Saved/RouteTests/${label}_$test.log" | grep -v "exit code 0" | cut -c1-240; done
