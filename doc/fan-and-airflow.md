# Fan and airflow

Back to the [README](../README.md).

## Fan and recirculation

* On an `R` unit every **Dry** or **Cool** request opens the recirculation
  damper and runs the fan (damper first, fan after a delay, then the
  compressor). [*Recirculation damper*](entity-reference.md#recirculation-damper) and [*Supply fan output*](entity-reference.md#supply-fan-output) show it. So an
  `R` unit never dehumidifies on passive airflow; the fan runs at least at its
  band minimum.
* With no request (off, or on and idle) the fan is off and only the MVHR moves
  air: [*Supply fan status*](entity-reference.md#supply-fan-status) reads *Off*.
* A non-`R` unit has no fan and no damper and dehumidifies on the MVHR flow
  alone.

Sources, vendor statements and an unofficial field workaround:
[UNIT_BEHAVIOUR §6.2](references/UNIT_BEHAVIOUR.md#62-recirculation).

## The VMC contact for the MVHR

The unit's potential-free `VMC` contact can tell the MVHR to change its speed, or
a heat pump to go into cooling mode, while the unit works. It closes and opens
together with the recirculation damper, so it can stay closed after the request has
ended:

* **Firmware 9.2 and older:** it opens when the request ends.
* **Firmware 9.3:** it opens after the water has run on, up to about 4 minutes later
  with hej.luft's settings ([Pb01_DelayOff_WaterValve](references/MODBUS_REGISTERS.md#pb01)).

A blocking alarm opens it at once. These times follow from hej.luft's description
and are not measured. There is no entity for the contact; on an `R` unit
[*Recirculation damper*](entity-reference.md#recirculation-damper) shows the same
command. Details:
[UNIT_BEHAVIOUR §2.4](references/UNIT_BEHAVIOUR.md#24-terminals).

## Airflow sensors

Three computed sensors estimate the recirculation airflow from the fan output:
[*Supply fan airflow*](entity-reference.md#supply-fan-airflow), live in m³/h and updated every poll, and two static ones
with the configured maximum ([entity reference](entity-reference.md)). The
formula is proportional, `Q = (output % / 100) × Q_max`. The fan counts as
running only when the unit's own fan status says *On* or *Stopping* (the
run-on); otherwise the estimate is 0 m³/h.

`Q_max` comes from the model (HRDS+ 30: 300 m³/h, HRDS+ 50: 500 m³/h). Change
*Supply fan max airflow (m³/h)* under **Configure** if your duct or filter
changes the flow at 100 %. It is an open-loop estimate: loaded filters or
restrictive ducts make the real flow lower. The derivation and a two-point
calibration recipe are in
[Translating fan speed to airflow](references/README.md#translating-fan-speed-to-airflow).

## Fan speed

**The fan is the unit's; Home Assistant shows it but cannot switch it or set a
speed directly.** The unit runs the fan with every dehumidify or integration
request and stops it after a run-on. It has no register for a fan-speed request
from Modbus: [PM20_SupplyFan_Manual](references/MODBUS_REGISTERS.md#pm20) ("manual fan speed") holds the **display's** manual request,
the unit sets it itself, and a value written to it has no effect. So there is no fan
entity and the climate has no fan mode; the fan is shown by readings only
([*Supply fan running*](entity-reference.md#supply-fan-running), [*Supply fan status*](entity-reference.md#supply-fan-status), [*Supply fan output*](entity-reference.md#supply-fan-output), [*Manual fan speed*](entity-reference.md#manual-fan-speed)).

<img src="images/fan-settings.png" width="400" alt="Fan settings in the Configuration section: minimum and maximum speeds, minimum runtime and post-run time">

What you can change over Modbus is the speed band:
[*Fan min speed (dehumidify)*](entity-reference.md#fan-min-speed-dehumidify) and
[*Fan max speed (dehumidify)*](entity-reference.md#fan-max-speed-dehumidify) while dehumidifying,
[*Fan min speed (cooling)*](entity-reference.md#fan-min-speed-cooling) and
[*Fan max speed (cooling)*](entity-reference.md#fan-max-speed-cooling) while cooling. The fan starts at the band minimum (50 %
as shipped) and the unit keeps its speed within the band. On the reference unit,
raising the minimum above the running speed raised the fan within a minute;
lowering it did not slow the fan. Whether the next run then starts at the new
minimum is not tested.
Lowering the maximum and the cooling band are not tested. Each change is a write
to the unit's memory, so do not drive the band from a control loop. Details:
[UNIT_BEHAVIOUR §6.1](references/UNIT_BEHAVIOUR.md#61-fan); the
open tests: [`plans/fan-speed-tests.md`](../plans/fan-speed-tests.md).

For free control of the speed, the unit takes a 0–10 V signal on its `FAN+`
terminals, placed across the band ([UNIT_BEHAVIOUR §2.4](references/UNIT_BEHAVIOUR.md#24-terminals)).
