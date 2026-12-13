"""Step 2: clean the data, answer EDA questions, and save charts.

Run:  python eda.py
Needs: pip install pandas matplotlib plotly
Outputs: charts/*.png (static) and charts/*.html (interactive Plotly)
Write 2-3 sentences of YOUR OWN interpretation under each chart for the story.
"""
import os
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px

os.makedirs("charts", exist_ok=True)

CATS = ["Good", "Moderate", "Unhealthy for Sensitive", "Unhealthy",
        "Very Unhealthy", "Hazardous"]


def pm25_category(v):
    """US EPA PM2.5 breakpoints (24h). Check the version you cite in your report."""
    if v <= 9.0: return "Good"
    if v <= 35.4: return "Moderate"
    if v <= 55.4: return "Unhealthy for Sensitive"
    if v <= 125.4: return "Unhealthy"
    if v <= 225.4: return "Very Unhealthy"
    return "Hazardous"


# ---------- Load and clean ----------
df = pd.read_csv("chattogram_daily_main.csv", parse_dates=["date"])
print("Raw shape:", df.shape)
print("Missing values:\n", df.isna().sum())
df = df.drop_duplicates("date").sort_values("date").reset_index(drop=True)
df = df[(df.pm25 >= 0) & (df.humidity.between(0, 100))]  # sanity checks
df["category"] = df.pm25.apply(pm25_category)
df["year"] = df.date.dt.year
df["month"] = df.date.dt.month
df["dow"] = df.date.dt.day_name()
df["season"] = df.month.map(lambda m: "Winter" if m in (12, 1, 2) else
                            "Pre-monsoon" if m in (3, 4, 5) else
                            "Monsoon" if m in (6, 7, 8, 9) else "Post-monsoon")
df.to_csv("chattogram_daily_clean.csv", index=False)
print("Clean shape:", df.shape)

# ---------- Q1: yearly trend ----------
yearly = df.groupby("year").pm25.mean()
print("\nQ1 Yearly mean PM2.5:\n", yearly.round(1))
yearly.plot(kind="bar", color="steelblue", title="Q1: Average PM2.5 by year (partial years at the edges)")
plt.ylabel("PM2.5 (ug/m3)"); plt.tight_layout(); plt.savefig("charts/q1_yearly.png"); plt.close()

# ---------- Q2: monthly pattern ----------
monthly = df.groupby("month").pm25.mean()
print("\nQ2 Monthly mean PM2.5:\n", monthly.round(1))
monthly.plot(marker="o", title="Q2: PM2.5 peaks in the dry winter months")
plt.xlabel("Month"); plt.ylabel("PM2.5"); plt.tight_layout()
plt.savefig("charts/q2_monthly.png"); plt.close()

# ---------- Q3: season comparison ----------
order = ["Winter", "Pre-monsoon", "Monsoon", "Post-monsoon"]
seas = df.groupby("season").pm25.mean().reindex(order)
print("\nQ3 Season means:\n", seas.round(1))
seas.plot(kind="bar", color="darkorange", title="Q3: Winter vs monsoon PM2.5")
plt.tight_layout(); plt.savefig("charts/q3_season.png"); plt.close()

# ---------- Q4: category share ----------
share = df.category.value_counts(normalize=True).reindex(CATS).fillna(0) * 100
print("\nQ4 Category share (%):\n", share.round(1))
share.plot(kind="barh", title="Q4: Share of days in each AQI category (%)")
plt.tight_layout(); plt.savefig("charts/q4_category.png"); plt.close()

# ---------- Q5: wind vs PM2.5 ----------
print("\nQ5 corr(wind, pm25):", round(df.wind.corr(df.pm25), 3))
plt.scatter(df.wind, df.pm25, s=6, alpha=0.4)
plt.title("Q5: Does wind clear the air?"); plt.xlabel("Wind (km/h)"); plt.ylabel("PM2.5")
plt.tight_layout(); plt.savefig("charts/q5_wind.png"); plt.close()

# ---------- Q6: rain effect ----------
df["rainy"] = df.rain > 1
print("\nQ6 PM2.5 rainy vs dry:\n", df.groupby("rainy").pm25.mean().round(1))
df.groupby("rainy").pm25.mean().rename({False: "Dry", True: "Rainy (>1mm)"}).plot(
    kind="bar", title="Q6: Rain washes pollutants out")
plt.tight_layout(); plt.savefig("charts/q6_rain.png"); plt.close()

# ---------- Q7: weekday ----------
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
print("\nQ7 Weekday means:\n", df.groupby("dow").pm25.mean().reindex(days).round(1))

# ---------- Q8: today vs tomorrow ----------
print("\nQ8 corr(today, tomorrow):", round(df.pm25.corr(df.pm25.shift(-1)), 3))

# ---------- Q9: days above WHO 24h guideline (15 ug/m3) ----------
pct = (df.pm25 > 15).mean() * 100
print(f"\nQ9 Days above WHO 15 ug/m3: {pct:.1f}%")

# ---------- Q10: correlation heatmap numbers ----------
print("\nQ10 Correlation with PM2.5:\n",
      df[["pm25", "pm10", "no2", "o3", "temp", "humidity", "wind", "rain", "pressure"]]
      .corr()["pm25"].round(2))

# ---------- Interactive charts (Plotly) ----------
fig1 = px.line(df, x="date", y="pm25", color_discrete_sequence=["crimson"],
               title="Daily PM2.5 in Chattogram (drag to zoom)")
fig1.add_hline(y=15, line_dash="dash", annotation_text="WHO 24h guideline")
fig1.write_html("charts/interactive_timeseries.html")

fig2 = px.box(df, x="month", y="pm25", color="year",
              title="PM2.5 distribution by month (filter by year in legend)")
fig2.write_html("charts/interactive_box_by_month.html")

print("\nDone. See charts/ folder and chattogram_daily_clean.csv")
