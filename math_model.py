import csv
import math
from dataclasses import dataclass
import matplotlib.pyplot as plt


# -----------------------------
# ДАННЫЕ СТУПЕНЕЙ
# -----------------------------
@dataclass
class Stage:
    idx: int
    thrust_kN: float
    m_start_t: float
    m_end_t: float
    burn_s: float


STAGES = [
    Stage(14, 2599.9, 144.9, 132.3, 200.0),
    Stage(13, 1039.9, 132.3, 125.9, 267.0),
    Stage(12, 614.12, 125.9, 101.9, 111.0),
    Stage(11, 791.59, 55.4, 44.2, 24.0),
    Stage(10, 13.88, 31.2, 30.0, 153.0),
    Stage(9, 13.88, 24.6, 24.6, 0.0),
    Stage(8, 13.88, 22.2, 22.2, 0.0),
    Stage(7, 13.88, 22.1, 22.1, 0.0),
    Stage(6, 13.88, 20.1, 18.3, 235.0),
    Stage(5, 47.91, 11.4, 8.8, 85.0),
    Stage(4, 14.78, 8.8, 8.8, 0.0),
    Stage(3, 14.78, 8.8, 8.8, 0.0),
    Stage(2, 14.78, 7.2, 6.2, 56.0),
    Stage(1, 14.78, 5.9, 4.9, 56.0),
    Stage(0, 14.78, 4.6, 2.6, 113.0),
]


# -----------------------------
# ПАРАМЕТРЫ ЧЁРНОЙ ДЫРЫ / МОДЕЛИ
# -----------------------------
C = 299_792_458.0  # м/с (для перевода малых приращений скорости)
M = 0.493          # масса ЧД (геом. ед.)
r0 = 8.874         # начальный радиус орбиты (геом. ед.)

K_THRUST = 0.0000002  # коэффициент перевода тяги в рост быстроты, Коэффициент подбирается так, чтобы графики имели реалистичную форму; мы не калибруем тягу в ОТО строго
EPS = 0.0000000001 # используется для предотвращения ошибки деления на ноль

def alpha_of_r(r):
    return math.sqrt(max(EPS, 1.0 - 2.0 * M / r))


def gamma_of_V(V):
    return 1.0 / math.sqrt(max(EPS, 1.0 - V * V))


def r_from_V(V):
    # V^2 = M/(r-2M) -> r = 2M + M/V^2 - вывод формулы для радиуса
    V2 = max(EPS, V * V)
    return 2.0 * M + M / V2


def simulate(dt = 1.0, csv_path: str = "bh_multistage_log.csv"):
    # Начальная локальная скорость, соответствующая r0 
    V = math.sqrt(M / (r0 - 2.0 * M))
    eta = math.atanh(V)  # быстрота

    t = 0.0
    r = r0

    # создание списков для данных
    T, R, Vloc, Mass, StageId, Earr = [], [], [], [], [], []

    # запись в CSV-файл
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t_s", "stage", "mass_t", "V_local", "r_geom", "E"])

        for i, st in enumerate(STAGES):
            # Если burn_s == 0: это "пустая" стадия (разделение)
            if st.burn_s <= 0.0:
                # Мгновенно фиксируем точку и переходим дальше
                V_now = math.tanh(eta)
                r = r_from_V(V_now)
                m_now = st.m_start_t

                a = alpha_of_r(r)
                g = gamma_of_V(V_now)
                E = a * g

                T.append(t); R.append(r); Vloc.append(V_now); Mass.append(m_now); StageId.append(st.idx); Earr.append(E)
                w.writerow([t, st.idx, m_now, V_now, r, E])
                continue

            # Иначе — горение: масса линейно, скорость растёт по быстроте
            steps = int(math.ceil(st.burn_s / dt))
            for k in range(steps):
                # доля прогресса в стадии
                tau = min(st.burn_s, (k + 1) * dt)
                frac = tau / st.burn_s

                # Масса аппарата в тоннах 
                m_now = st.m_start_t + frac * (st.m_end_t - st.m_start_t)

                # Рост быстроты: η += (K * thrust) * dt
                # (это эвристика, чтобы учитывать различие тяг ступеней без "жёсткой ОТО-оптимизации")
                eta += (K_THRUST * st.thrust_kN) * dt

                V_now = math.tanh(eta)
                r = r_from_V(V_now)

                a = alpha_of_r(r)
                g = gamma_of_V(V_now)
                E = a * g

                # лог
                t += dt
                T.append(t); R.append(r); Vloc.append(V_now); Mass.append(m_now); StageId.append(st.idx); Earr.append(E)
                w.writerow([t, st.idx, m_now, V_now, r, E])

    return T, R, Vloc, Mass, StageId, Earr, csv_path


def main():
    T, R, Vloc, Mass, StageId, Earr, csv_path = simulate(dt=1.0)

    print(f"CSV сохранён: {csv_path}")
    print(f"Последняя точка: t={T[-1]:.1f}s, stage={StageId[-1]}, m={Mass[-1]:.2f}t, V={Vloc[-1]:.6f}, r={R[-1]:.6f}, E={Earr[-1]:.6f}")

    # График 1: r(t)
    plt.figure()
    plt.plot(T, R)
    plt.title("r(t) — радиальная координата")
    plt.xlabel("t, с")
    plt.ylabel("r геом. ед.")
    plt.grid(True, alpha=0.3)

    # График 2: V_local(t)
    plt.figure()
    plt.plot(T, Vloc)
    plt.title("V_local(t) — локальная тангенциальная скорость")
    plt.xlabel("t, с")
    plt.ylabel("V м/с")
    plt.grid(True, alpha=0.3)

    # График 3: mass(t) 
    plt.figure()
    plt.plot(T, Mass)
    plt.title("m(t) — масса аппарата")
    plt.xlabel("t, с")
    plt.ylabel("m, т")
    plt.grid(True, alpha=0.3)

    plt.show()


if __name__ == "__main__":
    main()
