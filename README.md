# Zippto Night Owl: should midnight to 4 AM delivery stay?

- **Live dashboard:** https://zippto-night-delivery-910.streamlit.app/
- **Code:** the notebook (`.ipynb`) and `app.py` in this repo
- **12 answers with queries:** [answer_table.csv](answer_table.csv)

## 1. CFO memo

**Decision: stop free night delivery now. Keep nights in Bengaluru at a ₹25 fee, run Mumbai as an 8-week trial at the same fee, and pause nights in Gurugram and Hyderabad.**

As run, nights lost about ₹6.32 lakh between 28 September and 22 November 2026.

**Evidence**
1. **Store cost sinks nights.** Margin per order is −₹21.52 at night and +₹97.17 by day. A night order earns ₹48.71 before the ₹2,300 store-night cost. Night rider cost is also higher (₹58 against about ₹35). Only 1 of 16 night stores covered its cost. Gurugram and Hyderabad caused 84% of the loss.
2. **Free delivery does not pay.** It raised night orders per user by 14.85% but cut margin per user by ₹7.47. The weekly lift fell from 37% to zero.
3. **Night orders appear to be extra demand.** Against similar customers, night users' day orders did not change (−0.03 per user over 8 weeks, 95% CI −0.09 to +0.02). They chose to order at night, so this is not proof.

| Option (8 weeks, night only) | Result | After refunds |
|---|---|---|
| As run: 4 cities, half free | −₹6.32 lakh | −₹7.15 lakh |
| 4 cities, everyone pays ₹25 | −₹3.68 lakh | −₹4.46 lakh |
| Bengaluru + Mumbai, half free | −₹1.02 lakh | −₹1.58 lakh |
| **Bengaluru + Mumbai, everyone pays ₹25** | **+₹0.64 lakh** | **+₹0.11 lakh** |

Fee options are estimates: all users in each city are assumed to order and earn like its control group. Within the recommended option, Bengaluru is about +₹0.73 lakh and Mumbai about −₹0.09 lakh before refunds (95% sampling ranges +₹0.38 to +₹1.07 lakh and −₹0.41 to +₹0.23 lakh).

**Mumbai trial target:** continue only if its night stores cover ₹2,300 per store per night.

**Risks:** the recommended option is only about breakeven. Savings need night store costs to be truly avoidable. Pausing two cities may affect loyalty, which this data cannot measure. There are only 8 weeks of night data.

## 2. Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| Duplicate orders (1,133 exact; others differ in format or source) | 3,702 | Standardised, then kept one row per `order_id` |
| City spellings (13 variants) | 102,359 raw rows non-standard | Mapped to 4 cities |
| UTC timestamps (`legacy_pos`) mixed with IST | 102,224 raw rows | Added 5 h 30 min before labelling night/day |
| Test orders | 917 raw, 900 after de-duplication | Removed |
| Refunds as negative rows with `-R` suffix | 10,128 raw, 10,005 after de-duplication | Removed suffix, linked to the original order, dated to that order |
| Cancelled orders | 8,661 after cleaning | Excluded |

**Counts:** 340,249 raw → 336,547 after de-duplication → 335,647 after test removal → **316,981 delivered orders**.

**Checks passed:** every refund links to a delivered order; no night orders before launch; no night orders at non-night stores; 56 nights since launch.

**Further checks, all with 0 rows affected:** discount below 0 or above GMV; GMV of 0 or less; unknown customer, store or rider; rider city differing from order city; order before signup date; same customer, time and GMV under a different `order_id`.

**Promo codes:** `NIGHT15` appears only on night orders since launch (2,480 control, 2,837 free delivery; about 12.7% of GMV in both). `SAVE15` appears only on day orders (about 11.4% of GMV). Both are balanced across experiment groups.

## 3. Unit economics

`Net revenue = 22% × (GMV − discount) + delivery fee`

`Contribution = net revenue − rider cost by hour − ₹7 packaging − night store cost`

Night store cost is ₹2,300 × 16 stores × 56 nights = ₹20,60,800, or ₹70.23 per night order.

Illustration (not a real order): a ₹500 night order with no discount and a ₹25 fee gives ₹135 net revenue, ₹70 after rider (₹58) and packaging, and −₹0.23 after store cost.

**Margin build-up per order (₹), since launch**

| City, period | Orders | GMV | Discount | Goods margin (22%) | Fee | Net revenue | Rider | Packaging | Store | Contribution |
|---|---|---|---|---|---|---|---|---|---|---|
| Bengaluru day | 48,679 | 574.42 | 11.70 | 123.80 | 15.00 | 138.80 | 34.81 | 7.00 | 0.00 | 96.98 |
| Bengaluru night | 10,070 | 477.32 | 10.74 | 102.65 | 11.75 | 114.39 | 58.00 | 7.00 | 51.16 | −1.77 |
| Mumbai day | 44,353 | 575.08 | 11.62 | 123.96 | 15.00 | 138.96 | 34.82 | 7.00 | 0.00 | 97.14 |
| Mumbai night | 8,973 | 472.94 | 10.77 | 101.68 | 11.33 | 113.01 | 58.00 | 7.00 | 57.42 | −9.41 |
| Gurugram day | 25,770 | 577.50 | 11.88 | 124.44 | 15.00 | 139.44 | 34.81 | 7.00 | 0.00 | 97.63 |
| Gurugram night | 5,239 | 471.39 | 10.92 | 101.30 | 11.38 | 112.68 | 58.00 | 7.00 | 98.34 | −50.65 |
| Hyderabad day | 25,581 | 575.15 | 11.80 | 123.94 | 15.00 | 138.94 | 34.80 | 7.00 | 0.00 | 97.14 |
| Hyderabad night | 5,061 | 478.21 | 11.08 | 102.77 | 11.89 | 114.65 | 58.00 | 7.00 | 101.80 | −52.14 |

**Margin per order by hour band, before store cost (₹)**

| City | Night 00-04 | 04-12 | 12-17 | 17-24 |
|---|---|---|---|---|
| Bengaluru | 49.39 | 97.70 | 99.50 | 95.38 |
| Mumbai | 48.01 | 97.62 | 98.39 | 96.29 |
| Gurugram | 47.68 | 98.12 | 99.33 | 96.50 |
| Hyderabad | 49.65 | 96.94 | 98.11 | 96.69 |

**Night margin per order after store cost:** Bengaluru −₹1.77, Mumbai −₹9.41, Gurugram −₹50.65, Hyderabad −₹52.14. Night orders are **not** margin-positive.

The margin follows the cost sheet formula, which does not deduct refunds. The "after refunds" column above shows that sensitivity.

## 4. The 12 answers

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders (16 weeks) | 316,981 |
| 2 | Net GMV since launch | Bengaluru ₹3,21,23,771.74; Mumbai ₹2,91,64,027.49; Gurugram ₹1,70,17,372.66; Hyderabad ₹1,68,15,852.52 |
| 3 | Night share of orders | 16.89% |
| 4 | AOV night / day | ₹475.08 / ₹575.30 |
| 5 | On-time night / day | 80.31% / 66.58% |
| 6 | Margin per order night / day | −₹21.52 / ₹97.17 |
| 7 | Most negative night city | Hyderabad |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate night / day | 2.719% / 1.810% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per user: free / control | 0.7467 / 0.6501, lift 14.85% |

## 5. Experiment readout

The fee was ₹0 for free delivery and ₹25 for control, at night only.

**Randomisation:** 21,098 vs 20,902 users (sample ratio p = 0.34), city balance p = 0.49, pre-launch orders p = 0.83.

| Per assigned user | Control | Free | Difference (95% CI) | p |
|---|---|---|---|---|
| Ordered at night (conversion) | 21.18% | 21.53% | +0.35 pts (−0.43 to 1.14) | 0.38 |
| Night orders | 0.650 | 0.747 | +0.097 (0.067 to 0.126) | <0.001 |
| Day orders | 3.421 | 3.454 | +0.033 (−0.026 to 0.091) | 0.28 |
| All orders | 4.071 | 4.201 | +0.129 (0.064 to 0.195) | <0.001 |
| AOV (₹, users who ordered) | 560.75 | 563.12 | +2.38 (−1.01 to 5.76) | 0.17 |
| Margin (₹) | 371.84 | 364.37 | −7.47 (−13.77 to −1.16) | 0.020 |
| Margin after refunds (₹) | 362.12 | 354.37 | −7.75 (−13.93 to −1.57) | 0.014 |

Margin here excludes the fixed night store cost.

**Novelty effect**

![Weekly lift](novelty.png)

The lift was 36.6% in week 1, 27.2% in week 2, about 10-14% in weeks 3-6, 7.5% in week 7 and 0% in week 8.

**Could the result be wrong?** Both groups share riders and stores, so one may affect the other. Eight weeks may not show long-term behaviour. Several metrics were tested, so the margin result (p = 0.02) is weaker evidence than the night-order lift.

## 6. Bonus analyses

### 6.1 Do night users order more during the day?

No clear change. 99.9% of night users were matched with other customers in the same city who had the same number of day orders before launch.

- Extra day orders per night user over 8 weeks: **−0.034** (95% CI −0.089 to +0.022).
- Weekly gap between the groups: +0.007 before launch, +0.0002 after.

![Day orders by week](habit.png)

Customers chose to order at night, so matching makes the comparison fairer but does not prove cause.

### 6.2 Four-week night demand forecast (23 November to 20 December 2026)

Two simple methods were tested on the last 14 days. "Same as last week" (error 7.6%, WAPE) was practically tied with a recent level adjusted by weekday (7.7%). The first was used.

| City | Forecast orders, 4 weeks | Per store per night | Needed to break even, as run |
|---|---|---|---|
| Bengaluru | 4,892 | 43.7 | 47.2 |
| Mumbai | 4,444 | 39.7 | 47.2 |
| Gurugram | 2,476 | 22.1 | 47.2 |
| Hyderabad | 2,340 | 20.9 | 47.2 |

![Night order forecast](forecast.png)

No city covers its store cost as run. At a ₹25 fee for everyone, break-even is about 37 orders; with about 7% fewer orders, Bengaluru would be near 41 and Mumbai near 37. The forecast repeats one week, so it cannot predict growth or holidays.

### 6.3 Ask the data

The dashboard has a question box for orders, GMV, net GMV, AOV, margin, on-time %, repeat rate, refund rate and night share. It matches keywords and is **not** an AI model. It shows how it read each question.

## 7. Dashboard

Orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, hour band, week and experiment group, with drill-down from city to store to hour. It also has Experiment, Forecast and Ask the data tabs.

## 8. AI judgment

**Where AI helped:** Claude (an AI assistant) wrote the cleaning, SQL, experiment, forecast and dashboard code, and drafted this report. I ran the code in Colab.

**How outputs were checked:** record-count checks at each cleaning step, the four data checks in section 2, and the sample ratio and balance tests.

**Where AI was wrong:** its first refund check assumed refunds used the same `order_id` as the original order. The result was 0 matches out of 10,128. The output showed an `-R` suffix, and the linking was fixed.

**Two more corrections:** the first recommendation combined Bengaluru and Mumbai, which hid that Mumbai alone was slightly negative; checking each city changed the decision. In testing, the question box also read "On-time % by city at night" as a night-share question, and the keyword rules were fixed.
