SPEED_UPDATES_PER_FLOOR = 10
SPEED_UPDATE_DELAY = 0.5
PROFILE_CURVE_WIDTH = 9.25

APPROACH_TIME = 0.5
APPROACH_SPEED = 25


def calculate_parabolic_speed(start_floor: int, end_floor: int) -> tuple[list[float], float]:
    speeds_normalized = []

    delays_between_each_speed = SPEED_UPDATE_DELAY

    floors_to_travel = abs(end_floor - start_floor)
    if floors_to_travel == 0:
        return speeds_normalized, delays_between_each_speed

    num_of_speed_changes = SPEED_UPDATES_PER_FLOOR * floors_to_travel

    for i in range(num_of_speed_changes):

        x = (i / (num_of_speed_changes - 1)) * PROFILE_CURVE_WIDTH if num_of_speed_changes > 1 else 5

        raw_speed = (-1 * ((x - 5) ** 2) + 25) * 4

        current_speed = max(0.0, min(100, raw_speed))

        speeds_normalized.append(round(current_speed, 2))

    return speeds_normalized, delays_between_each_speed
