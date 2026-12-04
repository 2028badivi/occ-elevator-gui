from motion_profile import calculate_parabolic_speed


if __name__ == "__main__":

    speeds, delay = calculate_parabolic_speed(1, 4)

    print(f"Delay between changes: {delay} seconds")

    print(f"Total speed steps calculated: {len(speeds)}")

    print("\n")

    print(f"Start speed:  {speeds[0]}")

    print(f"First 3 steps: {speeds[1:4]}")

    print(f"Peak speed:    {max(speeds):.2f}")

    print(f"Last 3 steps:  {speeds[-4:-1]}")

    print(f"Final speed:   {speeds[-1]}")

    print(f"Entire thing: {speeds}")
