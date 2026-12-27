# Water circuit and brine

Back to the [README](../README.md).

## Water circuit

The unit switches its water circuit itself: relay K5 drives the external valve
and, together with it, the pump output. The integration only shows it (*Water
valve / pump output*) and never overrides it.

<img src="images/diagnostic.png" width="400" alt="Diagnostic section of the HRDS+ device with the water circuit check, water condenser valve and water valve / pump output">

The [*Water circuit check*](entity-reference.md#water-circuit-check) sensor
(attribute `issues`) flags:

| Issue | Meaning |
|-------|---------|
| `pump_off_while_compressor_runs` | Compressor on but valve and pump off: no water through the condenser |
| `water_too_warm` | While circulating, the water is above [PC07](references/MODBUS_REGISTERS.md#pc07) (30 °C); alarm AL03 follows after [PA16](references/MODBUS_REGISTERS.md#pa16) |
| `water_below_compressor_limit` | While circulating, the water is below [PU08](references/MODBUS_REGISTERS.md#pu08): the compressor will not start and the unit runs on the [passive cold-water path](using.md#operating-modes-in-summer). Expected with cold brine in early summer, not a fault |
| `evaporator_above_target` | Possible problem, not proof of one: the evaporator stays warmer than it should while dehumidifying. The water flow **may** be too low, the water too warm, or the airflow too high for the unit ([commissioning check](references/UNIT_BEHAVIOUR.md#10-compressor)). Judged only without an integration request and with [PU11](references/MODBUS_REGISTERS.md#pu11) at its default of 6.0 °C: after 10 minutes of compressor operation, when the evaporator has been above 7.0 °C (or PU11 + [PU12](references/MODBUS_REGISTERS.md#pu12), if higher) for 2 minutes. PU11 and PU12 are read at setup; after changing them on the unit itself, reload the integration |
| `high_water_temperature_alarm` / `low_water_temperature_alarm` / `antifreeze_alarm` | AL03 / AL04 / AL16 active |
| `brine_unit_on_in_winter` | Brine circuit, winter, unit on. The anti-stagnation cycle pulses valve and pump and can blow short bursts of cold air; the handbook recommends switching the unit off in winter |
| `brine_guard_blocking` | The [brine temperature guard](#brine-temperature-guard) currently refuses requests |

With **Water register connected to = Brine circuit** the handbook forbids
heating and active winter dehumidifying, because the coil can freeze. The
integration therefore refuses winter integration requests regardless of the
heating option, and winter dehumidify requests unless a brine temperature guard
is configured and passing. Without a guard, the setup check flags [PU02](references/MODBUS_REGISTERS.md#pu02) if it
allows winter dehumidifying. The brine variants (handbook 4 to 6) switch an
additional brine pump through the unit's PM output; that is what *Water valve /
pump output* reflects. The maintainer's unit is wired as variant 6 (a branch
parallel to the heat pump), see [Tested units and installations](tested-setups.md).

## Brine temperature guard

The unit cannot tell how cold the brine is before it starts, and its own
protections react only after the fact
([UNIT_BEHAVIOUR §11.4](references/UNIT_BEHAVIOUR.md#114-water-temperature-thresholds-summary)).
If Home Assistant has a temperature sensor on the brine supply, for example from
the heat pump, set it as **Brine temperature guard sensor** in the options.
Then:

* A dehumidify or integration request, or switching the unit on while one is
  latched, **starts only while that sensor reads at least the minimum**
  (**Brine guard minimum temperature**, default 8 °C) **and has reported within
  the last 24 h**. This applies in every season and to any water circuit. A
  sensor that is unavailable, not numeric or not a temperature also blocks.
  Switching off is always allowed.
* 8 °C stays above the unit's own frost alarm (AL16, which stops the fan) and
  below [PU08](references/MODBUS_REGISTERS.md#pu08) (10 °C), so early-summer brine can still run the passive path.
* On a brine circuit a passing guard is what permits **dehumidifying in
  winter** (and only if [PU02](references/MODBUS_REGISTERS.md#pu02) allows it; the factory value is *Disabled*).
  Without a guard it is always refused. Winter heating stays impossible on
  brine, guard or not.
* [*Brine temperature guard*](entity-reference.md#brine-temperature-guard) (device class *problem*) is **on** while the guard
  blocks. Its attributes give the source, temperature, minimum, last report and
  reason (`too_cold`, `stale`, `unavailable`, `not_a_number`,
  `not_a_temperature`). It exists only when a sensor is configured and stays
  available while the Modbus link is down.

The guard decides whether a request may **start**. It does not stop a request
that is already running when the brine cools; the indicator turns on and the
unit's own protections (AL16, AL11) remain in charge.
