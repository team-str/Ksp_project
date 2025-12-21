import csv
import time

import krpc
import matplotlib.pyplot as plt


def log_ksp_flight(
    output_csv: str = None,
    sample_period_s = 1.0,
    stop_when_engines_off = True,
):
    """
    Логирование данных из KSP через kRPC.

    Строятся графики:
      - тангенциальная скорость vs время
      - масса корабля vs время
      - радиус от центра небесного тела vs время

    График высоты над поверхностью УБРАН,
    т.к. в математической модели используется радиус от центра.
    """

    # --- Подключение к KSP ---
    conn = krpc.connect(name="ksp_flight_logger")
    vessel = conn.space_center.active_vessel
    body = vessel.orbit.body
    body_rf = body.reference_frame

    # --- CSV ---
    if output_csv is None:
        output_csv = f"ksp_flight_log.csv"

    headers = [
        "ut_s",
        "dt_s",
        "radius_center_m",
        "mass_kg",
        "speed_tangential_mps",
        "thrust_N",
    ]

    # --- Массивы для графиков ---
    dt_list = []
    r_list = []
    mass_list = []
    vtan_list = []

    start_ut = conn.space_center.ut
    last_wall = time.time()
    engine_was_on = False

    print(f"Логирование начато. Файл: {output_csv}")
    print("Остановка: по окончанию работы последней ступени (thrust = 0)\n")

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        while True:
            ut = conn.space_center.ut
            dt = ut - start_ut

            flight = vessel.flight()
            altitude = flight.surface_altitude
            radius_center = body.equatorial_radius + altitude

            mass = vessel.mass
            thrust_N = vessel.thrust

            flight_body = vessel.flight(body_rf)
        
            v_tan = flight_body.horizontal_speed # соответствует тангенциальной скорости
        

            # --- CSV ---
            writer.writerow([
                ut,
                dt,
                radius_center,
                mass,
                v_tan,
                thrust_N,
            ])

            # --- Для графиков ---
            dt_list.append(dt)
            r_list.append(radius_center)
            mass_list.append(mass)
            vtan_list.append(v_tan)

            print(
                f"t={dt:.1f}s  "
                f"r={radius_center:.1f}m  "
                f"m={mass:.1f}kg  "
                f"Vtan={v_tan:.2f}m/s  "
                f"Thrust={thrust_N:.1f}N"
            )

            # --- УСЛОВИЕ ОСТАНОВКИ ---
            if stop_when_engines_off:
                if thrust_N > 0:
                    engine_was_on = True

                if engine_was_on and thrust_N == 0:
                    print("\nОстановка: последняя ступень отработала (тяга = 0).")
                    break

            # --- Частота измерений ---
            now = time.time()
            elapsed = now - last_wall
            time.sleep(max(0.0, sample_period_s - elapsed))
            last_wall = time.time()

    print("\nЛогирование завершено.")

    # ========= ГРАФИКИ =========

    plt.figure()
    plt.plot(dt_list, vtan_list)
    plt.title("Тангенциальная скорость vs время")
    plt.xlabel("Время, s")
    plt.ylabel("V_tan, m/s")
    plt.grid(True, alpha=0.3)

    plt.figure()
    plt.plot(dt_list, mass_list)
    plt.title("Масса корабля vs время")
    plt.xlabel("Время, s")
    plt.ylabel("m, kg")
    plt.grid(True, alpha=0.3)

    plt.figure()
    plt.plot(dt_list, r_list)
    plt.title("Радиус от центра vs время")
    plt.xlabel("Время, s")
    plt.ylabel("r_center, m")
    plt.grid(True, alpha=0.3)

    plt.show()

    return output_csv


if __name__ == "__main__":
    log_ksp_flight(
        output_csv = None,
        sample_period_s = 1.0,
        stop_when_engines_off = True,
    )
