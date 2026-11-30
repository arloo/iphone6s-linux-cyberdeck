# SPDX-License-Identifier: MIT
# Parameter selection only. Never loads a module or controls the charger.
# Inlined into the private runtime startup; the profile is an explicit token.
n71_select_two_hour_profile() {
    [ "$#" -eq 1 ] || return 1
    [ -f "$1" ] && [ ! -L "$1" ] || return 1
    n71_profile_value="$(cat "$1" 2>/dev/null)" || return 1
    case "$n71_profile_value" in
        n71-owner-two-hour-300ma-v1) CHARGE_INPUT_UA=300000 ;;
        n71-owner-two-hour-500ma-v1) CHARGE_INPUT_UA=500000 ;;
        *) return 1 ;;
    esac
    CHARGE_LEASE_SECONDS=7200
    CHARGE_MIN_CAPACITY=12
    CHARGE_MIN_VOLTAGE_UV=3350000
}
