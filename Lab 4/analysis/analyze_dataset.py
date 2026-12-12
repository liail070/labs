"""Explore the bundled educational patent dataset and test a hypothesis."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import pearsonr

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "patents_sample.csv"
OUTPUT_DIR = ROOT / "analysis" / "output"


def main() -> None:
    """Clean the sample, calculate descriptive statistics and save a plot."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(DATA_PATH)
    data["grant_year"] = pd.to_numeric(data["grant_year"], errors="coerce")
    data["times_cited"] = pd.to_numeric(data["times_cited"], errors="coerce")
    data = data.dropna(subset=["grant_year", "times_cited", "technology"])
    data["grant_year"] = data["grant_year"].astype(int)
    data["times_cited"] = data["times_cited"].astype(int)

    yearly = data.groupby("grant_year").size().rename("patent_count")
    technology = data.groupby("technology").size().sort_values(ascending=False)
    # Коэффициент рассчитывается средствами Pandas; SciPy даёт p-value теста.
    correlation = data["grant_year"].corr(data["times_cited"], method="pearson")
    _, p_value = pearsonr(data["grant_year"], data["times_cited"])
    q1, q3 = np.percentile(data["times_cited"].to_numpy(), [25, 75])
    interquartile_range = q3 - q1

    print("ОПИСАТЕЛЬНАЯ СТАТИСТИКА")
    print(data[["grant_year", "times_cited"]].describe().round(2))
    print("\nКоличество записей по технологиям:")
    print(technology.to_string())
    print(f"\nМежквартильный размах числа цитирований: {interquartile_range:.2f}")
    print(f"Корреляция Пирсона (год и число цитирований): r={correlation:.3f}, p={p_value:.4f}")

    fig, ax = plt.subplots(figsize=(10, 5))
    yearly.plot(kind="bar", ax=ax)
    ax.set_title("Число учебных патентных записей по годам")
    ax.set_xlabel("Год")
    ax.set_ylabel("Количество записей")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "patents_by_year.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5))
    technology.plot(kind="bar", ax=ax)
    ax.set_title("Распределение записей по технологическим направлениям")
    ax.set_xlabel("Направление")
    ax.set_ylabel("Количество записей")
    ax.tick_params(axis="x", rotation=35)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "patents_by_technology.png", dpi=160)
    plt.close(fig)

    report = (
        "Результат проверки гипотезы\n"
        "H0: линейная корреляция между годом и числом цитирований отсутствует (r = 0).\n"
        "H1: линейная корреляция между годом и числом цитирований существует (r != 0).\n"
        f"Pearson r = {correlation:.4f}; p-value = {p_value:.6f}; alpha = 0.05.\n"
        + ("H0 отклоняется: корреляция статистически значима.\n" if p_value < 0.05
           else "Нет оснований отклонить H0 на уровне значимости 0.05.\n")
        + "Важно: выборка синтетическая и учебная, поэтому результат иллюстрирует метод, "
          "а не реальные закономерности патентного рынка.\n"
    )
    (OUTPUT_DIR / "hypothesis_result.txt").write_text(report, encoding="utf-8")
    print("\n" + report)


if __name__ == "__main__":
    main()
