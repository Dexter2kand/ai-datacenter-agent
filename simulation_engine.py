from dataclasses import dataclass, asdict


@dataclass
class PowerSimulation:

    time: float = 0.0

    utility_available: bool = True
    generator_fault: bool = False
    generator_running: bool = False

    generator_start_delay: float = 15.0
    outage_time: float = 0.0

    battery_soc: float = 100.0
    battery_runtime: float = 120.0

    ats_source: str = "UTILITY"
    ups_mode: str = "ONLINE"

    rated_voltage: float = 400.0
    output_voltage: float = 400.0

    rated_load: float = 65.0
    output_load: float = 65.0

    servers_online: bool = True

    def update(self, dt=1.0):

        if dt <= 0:
            return asdict(self)

        self.time += dt

        # Generator and ATS

        if self.utility_available:

            self.outage_time = 0.0
            self.generator_running = False
            self.ats_source = "UTILITY"

        else:

            self.outage_time += dt

            self.generator_running = (
                not self.generator_fault
                and self.outage_time >=
                self.generator_start_delay
            )

            if self.generator_running:
                self.ats_source = "GENERATOR"
            else:
                self.ats_source = "NO INPUT"

        # UPS and battery

        if self.ats_source != "NO INPUT":

            self.ups_mode = "ONLINE"

            self.battery_soc = min(
                100.0,
                self.battery_soc + dt * 0.1
            )

        else:

            discharge = (
                100.0 / self.battery_runtime
            ) * dt

            self.battery_soc = max(
                0.0,
                self.battery_soc - discharge
            )

            if self.battery_soc > 0:
                self.ups_mode = "BATTERY"
            else:
                self.ups_mode = "OFFLINE"

        # Server power supply

        self.servers_online = (
            self.ups_mode != "OFFLINE"
        )

        self.output_voltage = (
            self.rated_voltage
            if self.servers_online else 0.0
        )

        self.output_load = (
            self.rated_load
            if self.servers_online else 0.0
        )

        return asdict(self)

    def power_failure(self):
        self.utility_available = False

    def restore_power(self):
        self.utility_available = True

    def fail_generator(self):
        self.generator_fault = True
        self.generator_running = False

    def repair_generator(self):
        self.generator_fault = False

    def reset(self):
        self.__init__()
        return asdict(self)


if __name__ == "__main__":

    simulation = PowerSimulation()

    simulation.power_failure()

    for second in range(25):

        state = simulation.update()

        print(
            f"Time: {state['time']:5.0f}s | "
            f"ATS: {state['ats_source']:10s} | "
            f"UPS: {state['ups_mode']:8s} | "
            f"Battery: {state['battery_soc']:.1f}% | "
            f"Voltage: {state['output_voltage']} V"
        )