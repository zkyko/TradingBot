# Volume Profile Engine

## Purpose

Build a custom Volume Profile engine that replicates the behavior of the Volume Profile tools used in TradingView.

This engine will be used inside the local ProjectX Market Data Platform.

The goal is NOT to generate trade signals.

The goal is to accurately calculate and display volume distribution at price.

This is a foundational component that future trading systems will rely on.

---

# Trading Philosophy

Volume Profile is the primary market structure tool.

The platform should be capable of calculating:

* POC (Point of Control)
* VAH (Value Area High)
* VAL (Value Area Low)
* HVN (High Volume Nodes)
* LVN (Low Volume Nodes)

The profile should update continuously as new market data arrives.

Profiles are considered "developing" profiles.

---

# Profile Types

## Weekly Developing Profile

Purpose:

Display the current week's volume profile.

Start:

Sunday 5:00 PM Central Time

End:

Current moment

Behavior:

As new candles arrive:

* Volume profile updates
* POC updates
* VAH updates
* VAL updates

Profile extends throughout the trading week.

Reset occurs at the next Sunday 5:00 PM session open.

---

## Asia Session Developing Profile

Purpose:

Display overnight session profile.

Example:

Wednesday June 17

Session starts:

Tuesday June 16 @ 5:00 PM Central Time

Session ends:

Wednesday June 17 @ 1:00 AM Central Time

Behavior:

Profile remains visible after session closes.

Profile values remain fixed until next Asia session begins.

---

## Future Profiles

Not Phase 1:

* Daily Profile
* RTH Profile
* London Session Profile
* Custom Anchored Profile
* Fixed Range Profile

---

# Data Source

Primary source:

ProjectX historical and realtime bars.

Current implementation:

OHLCV candles

Future implementation:

Trade-level volume events

Future implementation should always be preferred when available.

---

# TradingView Compatibility

Target behavior:

TradingView Fixed Range Volume Profile

Current settings:

Rows Layout:
Number of Rows

Rows:
1000

Volume:
Up / Down

Value Area:
70%

Extend Right:
Enabled

---

# Calculation Method

## Step 1

Determine profile range.

Example:

Weekly Profile

Start:
Sunday 5:00 PM

End:
Current time

Collect all bars within range.

---

## Step 2

Determine price range.

Example:

Highest High:
7600.00

Lowest Low:
7500.00

Range:
100 points

---

## Step 3

Create profile rows.

TradingView configuration:

1000 rows

Formula:

row_height =
(high_price - low_price)
/
1000

Example:

100 point range

1000 rows

Row height:

0.10

---

## Step 4

Distribute volume.

Current implementation:

Approximate volume allocation using OHLCV candles.

For each candle:

Determine all profile rows intersecting the candle.

Distribute candle volume across intersecting rows.

Future:

Use actual trade-level volume.

---

## Step 5

Calculate Total Volume Per Row

Store:

price_low
price_high
up_volume
down_volume
total_volume

---

## Step 6

Calculate POC

Definition:

Price row with the highest total volume.

Formula:

POC =
max(volume)

---

## Step 7

Calculate Value Area

Target:

70%

Procedure:

1. Start at POC.
2. Expand upward and downward.
3. Add highest neighboring volume rows first.
4. Continue until 70% of total volume is included.

Outputs:

VAH
VAL

---

# Output Structure

```json
{
  "profile_type": "weekly",
  "start_time": "...",
  "end_time": "...",
  "poc": 7488.75,
  "vah": 7520.25,
  "val": 7468.50,
  "rows": [
    {
      "price_low": 7488.70,
      "price_high": 7488.80,
      "up_volume": 4200,
      "down_volume": 2100,
      "total_volume": 6300
    }
  ]
}
```

# API Endpoints

Weekly Profile

GET

/api/analytics/profile/weekly

Parameters:

contract_id
rows
value_area

Example:

/api/analytics/profile/weekly?contract_id=ESU6&rows=1000&value_area=70

Asia Profile

GET

/api/analytics/profile/asia

Parameters:

contract_id
rows
value_area

Example:

/api/analytics/profile/asia?contract_id=ESU6&rows=1000&value_area=70

# Frontend Visualization

Display:

Volume histogram on right side of chart.

Draw:

POC line

Style:

* Thick line
* Distinct color

Draw:

VAH line

Draw:

VAL line

Display labels:

POC
VAH
VAL

Profile should extend right beyond current candle.

Equivalent to TradingView "Extend Right" option.

# Performance Requirements

Profile calculations should be cached.

Recalculate only when:

* New bar arrives
* New trade arrives
* Session changes

Avoid recalculating full profile on every UI refresh.

# Future Enhancements

Phase 2

* True trade-level volume profile
* HVN detection
* LVN detection
* Anchored volume profile
* Session comparison
* Composite profile

Phase 3

* Market structure analysis
* Volume profile statistics
* Trade journaling integration
* AI setup classification

# Explicitly Out Of Scope

Not included:

* Trade signals
* Entry recommendations
* Position sizing
* Risk management
* AI decision making
* Automated trading

This component is strictly responsible for volume profile generation and visualization.
