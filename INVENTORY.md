# Evaluation Pool Inventory — Mission 18 (Science & Engineering)

- **Submitter:** `0xA93A265cCdc06E3EcD8D95E1bB3609c58022FBb1`
- **Node:** `https://devnode.telegraphprotocol.com` (Ethereum Sepolia, `chain_id: 11155111`)
- **Verified at:** `2026-12-20T04:11:33Z` (Epoch 231)
- **Totals:** **120 admitted**, **0 rejected**, **0 duplicate**, **0 quarantined**, **120 unique `row_hash` values**

## Per-intent breakdown

| Canonical Intent ID | Uploaded | Admitted | Rejected | Provenance | Pool Submitters (Epoch 231) | Domain Coverage |
|---|---:|---:|---:|---|---:|---|
| `GRID_POWER_PRICE` | 12 | 12 | 0 | `attested` | **3 / 3 (unlocked)** | TOU workshop tariffs, kW demand charges, PF kVA savings, PV net-metering, 3-phase motor load, transformer core/copper losses, BESS arbitrage, ENTSO-E MWh-to-kWh VAT, chiller COP, tiered blocks, EV fleet |
| `SENSOR_TELEMETRY_VERIFY_GENERAL` | 12 | 12 | 0 | `attested` | 8 / 3 | Type-K CJC offset, 2-wire PT100 lead bias, 12-bit ADC clipping, Hall zero drift, missing timestamps, DST ambiguity, ultrasonic speed-of-sound temp error, MEMS 1g bias, strain-gauge thermal drift, pH Nernst slope, bar/psi unit mismatch, stuck flatline |
| `REGRESSION_VERIFY_GENERAL` | 12 | 12 | 0 | `attested` | 7 / 3 | Time-series random-shuffle leakage, scaler-before-split leakage, RMSE vs MAE outliers, solar MAPE zero-division, GroupKFold motor leakage, R2 vs collinear noise, degree-9 vs degree-2 overfitting, log retransformation bias, out-of-range extrapolation, heteroscedasticity, negative test R2, Ridge multicollinearity |
| `CODE_REVIEW_GENERAL` | 12 | 12 | 0 | `attested` | 22 / 3 | C integer division ADC bug, PID integral windup, uint16 encoder wraparound, rad/deg trig error, catastrophic cancellation variance, STM32 ISR ring-buffer race, NaN EMA poisoning, negative sqrt rounding crash, Modbus CDAB word order, trapezoidal `T/n` off-by-one, float32 Unix timestamp quantization, parallel resistor zero-division |
| `CODE_PATCH_VERIFY_GENERAL` | 12 | 12 | 0 | `attested` | 8 / 3 | Stefan-Boltzmann Kelvin patch, Newton-Raphson derivative guard, Butterworth Nyquist normalization, CRC-16/MODBUS init `0xFFFF`, Bernoulli bar-to-Pa SI fix, FFT bin spacing `fs/N`, 32-bit timer wraparound, thermistor LUT bounds, median NaN filter, Kalman gain `H.T`, ISO-8601 offset sign, locked telemetry snapshot |
| `QUESTION_ANSWERING_GENERAL` | 12 | 12 | 0 | `attested` | 16 / 3 | 6061-T6/7075-T6/5052-H32 selection, RC cutoff & phase, MOSFET heatsink `Rth_sa`, cantilever deflection, pipe Reynolds number, 4S3P LiFePO4 pack Wh/C-rate, ideal gas vessel pressure, Nyquist aliasing, 1 oz PCB trace resistance, M10 bolt torque & scatter, +6 dB voltage/power ratio, Wye vs Delta 3-phase heater |
| `FACT_CHECK_GENERAL` | 12 | 12 | 0 | `attested` | 16 / 3 | 6061-O vs 6061-T6 temper, SAC305 vs Sn63/Pb37 melting point, Carnot Kelvin vs Celsius, USB PD 3.0 vs 3.1 EPR, IP68 vs IP66 IEC 60529, AWG inverse gauge, IEC 61000-4-2 Level 4 ESD, 1 atm vs 1 bar, LFP vs NMC nominal voltage, speed of sound vs temp, ANSI Type-K polarity, 100 MHz scope rise time |
| `CONTENT_EXTRACTION_GENERAL` | 12 | 12 | 0 | `attested` | 8 / 3 | Temp sensor datasheet, MOSFET `RDS(on)` conditions, LiFePO4 cycle test conditions, op-amp noise specs, buck converter efficiency loss, IMU noise specs, ASTM E8 tensile test peak force, thermal chamber ramp time, PV STC/NOCT ratings, MEMS mic dBV/Pa to mV/Pa, 4-20 mA PLC loop voltage, water lab censored MDL |
| `RESEARCH_SYNTHESIS_GENERAL` | 12 | 12 | 0 | `attested` | 7 / 3 | Na-ion vs LFP mismatched protocols, GaN vs SiC switching losses, perovskite damp-heat vs outdoor aging, solid-state stack pressure, amine CCS vs DAC energy penalty, accelerometer vs AE bearing faults, LPBF Ti-6Al-4V HIP + machining, SWRO+ERD vs FO SEC, LoRaWAN SF7/SF12 vs NB-IoT, TIM bulk k vs contact resistance, BESS calendar vs cycling aging, magmeter vs ultrasonic flowmeters |
| `CODE_GENERATION_GENERAL` | 12 | 12 | 0 | `attested` | 6 / 3 | Beta NTC solver, 3-phase power calculator, chronological splitter, CRC-16/MODBUS, Coulomb SOC counter, Hampel MAD outlier detector, SI pressure converter, IPC-2221 trace width, Welford variance, domain-checked `safe_lerp`, 1st-order digital RC LPF, steady-state junction temperature |
| **Total** | **120** | **120** | **0** | **`attested`** | **10 intents** | **All rows <= 400-char prompt, <= 700-char truth** |

## Pool activation note (`GRID_POWER_PRICE`)

Before upload (Epoch 231), `GRID_POWER_PRICE` had `submitters: 2` (`eligible: 31`), one contributor short of the `min_submitters: 3` threshold. After uploading 12 distinct engineering tariff calculation rows (`admitted: 12`), live devnode status reports `submitters: 3 / 3` (`min_submitters: 3`), qualifying the pool for activation at the Epoch 232 snapshot freeze.

## Primary public reference sources

- NIST SI Units & Sensor Science (`nist.gov`)
- U.S. EIA Electricity Data (`eia.gov`) & ENTSO-E Transparency Platform (`transparency.entsoe.eu`)
- IEEE Standards (`standards.ieee.org`)
- MatWeb Material Property Data (`matweb.com`)
- SciPy & scikit-learn Documentation (`docs.scipy.org`, `scikit-learn.org`)
- OpenAlex Open Research Catalogue (`openalex.org`)
- Python 3 Standard Library & C Reference (`docs.python.org`, `en.cppreference.com`)
