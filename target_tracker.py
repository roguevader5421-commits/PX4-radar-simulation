import math
import time


class SyntheticTarget:
    def __init__(self, name, start_range, start_bearing,
                 speed, direction):
        self.name = name
        self.start_range = start_range
        self.start_bearing = start_bearing
        self.speed = speed
        self.direction = direction
        self.start_time = time.time()

    def update(self):
        elapsed = time.time() - self.start_time

        # Simulated target movement
        distance = self.start_range + (
            self.speed * elapsed * self.direction
        )

        # Keep target inside the radar display
        distance = max(20, min(distance, 950))

        bearing = (self.start_bearing + elapsed * 3) % 360

        return {
            "name": self.name,
            "range": distance,
            "bearing": bearing
        }


targets = [
    SyntheticTarget("TARGET-01", 250, 45, 2, -1),
    SyntheticTarget("TARGET-02", 500, 180, 1, 1),
    SyntheticTarget("TARGET-03", 750, 270, 0.5, -1),
]


if __name__ == "__main__":
    try:
        while True:
            for target in targets:
                data = target.update()
                print(
                    f'{data["name"]}: '
                    f'Range={data["range"]:.1f} m, '
                    f'Bearing={data["bearing"]:.1f} deg'
                )

            print("-" * 45)
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nSynthetic target simulation stopped.")
