# Parameter backup and restore

Save the unit's parameters to a file and write them back, over the same Modbus
gateway the integration uses. Back to the [README](../README.md).

- [When you need it](#when-you-need-it)
- [What you need](#what-you-need)
- [Back up](#back-up)
- [Restore](#restore)
- [Load a few values](#load-a-few-values)
- [What is left out, and the options](#what-is-left-out-and-the-options)
- [Before you restore](#before-you-restore)

**Backup, dry run and [loading a few values](#load-a-few-values) have worked on
a real unit (HRDS+ 30, firmware 9.2). Writing a full restore has been tested only
against a simulated unit.** Check the dry run's table before you write anything.

## When you need it

A firmware update resets every parameter of the unit
([Firmware updates](references/VENDOR_PARAMETERS.md#firmware-updates)). Make a
backup before the update and restore it afterwards, or load hej.luft's file for
the new firmware.

## What you need

* Python 3.11 or newer, and `pymodbus`;
* a copy of this repository (`git clone`, or *Code → Download ZIP* on GitHub).
  The program reads the reference pages in it, and the Marketplace download of
  the integration does not contain them;
* the address of your [Modbus gateway](setup.md#the-modbus-gateway).

```
git clone https://github.com/mikopp/homeassistant-innova-hrds.git
cd homeassistant-innova-hrds
python3 -m venv .venv
source .venv/bin/activate
pip install 'pymodbus>=3.13.1'
```

The two `venv` lines give the program its own Python packages; some systems, such
as Homebrew on a Mac, refuse `pip install` without them. In a new terminal, go to
the folder and run the `source` line again. On Windows it is
`.venv\Scripts\activate`.

Start the program with `python3`, as below. Do not start it with `sh` or `bash`:
they cannot read Python and print errors such as `from: command not found`.

It does not need Home Assistant.

## Back up

```
python3 scripts/hrds_parameters.py <gateway-ip> backup
python3 scripts/hrds_parameters.py <gateway-ip> backup before_update.json --map
```

A backup only reads. It saves a JSON file, by default
`HRDS_fw<firmware>_<date>.json` in the current folder, and never overwrites a
file. With `--map` it also writes a [`.map` file](references/VENDOR_PARAMETERS.md#the-map-format)
with the same name, in the format of hej.luft's parameter files. That file
lacks the [left-out entries](#what-is-left-out-and-the-options), and whether
hej.luft's Parameters Manager loads it is not tested. Keep the JSON file: it
also records the firmware.

## Restore

Read [Before you restore](#before-you-restore) first. The file is your own
backup (`.json` or `.map`) or one of hej.luft's
[parameter files](references/VENDOR_PARAMETERS.md#parameter-files); choose the
one for your size, firmware and display there.

**1. Dry run.** This writes nothing and prints what differs. It counts fewer
registers than the backup has entries: the left-out and read-only ones are not
written, and holiday type ([PH04_HolidayType](references/MODBUS_REGISTERS.md#ph04)) is in the file twice.

```
python3 scripts/hrds_parameters.py <gateway-ip> restore before_update.json
```

**2. Write.** Switch the unit off, then add `--apply`:

```
python3 scripts/hrds_parameters.py <gateway-ip> restore before_update.json --apply
```

The program shows the unit's firmware and what the file says about its own, and
asks whether the values fit. Only `y` or `yes` writes anything. A `.map` file
does not say which firmware it is for, so check that yourself. `--yes` answers
the question for scripts.

Only the values that differ are written, and each one is read back. If some are
refused or the connection drops, the program lists them; run the same command
again to write what still differs.

If the program refuses a file and names an entry, you can remove that entry from
a JSON backup; it is then not written.

## Load a few values

To change some settings and leave the rest, for example a list of values from
hej.luft, use the second program. It takes a JSON file in the format of the
backup, with only the parameters to change:

```
python3 scripts/hrds_load.py <gateway-ip> values.json
python3 scripts/hrds_load.py <gateway-ip> values.json --apply
```

As with a restore, the first line is a dry run and the second writes after your
`yes`, and [Before you restore](#before-you-restore) applies. Before the first
write it saves the old values as `HRDS_undo_<date>_<time>.json` in the current
folder and prints the command that puts them back.

It refuses the whole file, and writes nothing, if

* one entry is more than a plain setting: commands, passwords, serial settings,
  temperature and humidity setpoints, schedule and holiday, the on/off and request enables,
  season selection, hardware setup (inputs and outputs, machine type, CAN,
  pressure ranges, refrigerant), and the compressor speeds
  hej.luft fixed ([PE27_MaxRPS_Cmp](references/MODBUS_REGISTERS.md#pe27) to
  [PE29_Frequency_Level2](references/MODBUS_REGISTERS.md#pe29));
* a value is outside the range the vendor advises;
* the file is for another firmware than the unit runs, or names none;
* a register number does not belong to its parameter. hej.luft's lists count
  registers from 1, so their numbers are one higher than the ones used here.

To make a file, copy a backup, keep the entries you need under `parameters` and
change `raw`: the value as the unit holds it (55 % is `5500`, 1.0 °C is `10`).
`value` and `unit` are only for reading and may be left out:

```
{
  "format": "hrds-parameters",
  "version": 1,
  "device": {"firmware": "9.2"},
  "parameters": {
    "kyPA16_Delay_TemperatureAlarm": {"register": 1732, "raw": 600}
  }
}
```

## What is left out, and the options

| What | Backup and restore |
|---|---|
| Commands: factory reset ([PH15_RestoreDefault](references/MODBUS_REGISTERS.md#ph15)), history reset ([PH18_HistoryReset](references/MODBUS_REGISTERS.md#ph18)), holiday start, test mode ([PT01_Testmode_ability](references/MODBUS_REGISTERS.md#pt01) to [PT11_Cmp_Perc_Test](references/MODBUS_REGISTERS.md#pt11)) | Never saved or written |
| Menu passwords ([PSd1_UserPassword](references/MODBUS_REGISTERS.md#psd1) to [PSd4_CostructorPassword](references/MODBUS_REGISTERS.md#psd4), [PSdM_ImportExportPassword](references/MODBUS_REGISTERS.md#psdm)) | Only with `--include-passwords`, on backup and on restore |
| Modbus address, baud rate, parity, stop bits ([PH11_Modbus_Address](references/MODBUS_REGISTERS.md#ph11) to [PH14_Modbus_StopBit](references/MODBUS_REGISTERS.md#ph14)) | Always in the backup; written only with `restore --include-serial`, last |
| The season in effect ([Mode_OperatingMode](references/MODBUS_REGISTERS.md#reg-1583), read-only) | Saved, never written; a difference is reported |

If your gateway does not use port 502 and Modbus address 1, add `--port N` and
`--unit N`.

**`--include-serial`** changes how the unit talks, so the connection can be lost
as soon as it is written. Then set the gateway (and `--unit`) to the new values,
power-cycle the unit and compare again with a dry run.

## Before you restore

* **Disable the integration** in Home Assistant (*Settings → Devices &
  services*, the integration's entry, menu *Disable*) and enable it afterwards.
  Without a display it keeps [PH01_Enable_OnOffByKey](references/MODBUS_REGISTERS.md#ph01) and
  [HA00_TH_Probe_Source](references/MODBUS_REGISTERS.md#ha00) at 0 by itself
  ([Without a display](setup.md#without-a-display)), and a gateway may allow
  only one connection.
* **Switch the unit off before `--apply`.** The restored settings include the
  input and output assignments. This is a precaution, not something tested.
* **The enables come from the file.** hej.luft's files turn off
  [*Enable on/off via Modbus (PH02)*](entity-reference.md#enable-on-off-via-modbus-ph02): turn it
  on again as described under
  [Firmware updates](references/VENDOR_PARAMETERS.md#firmware-updates). Your own
  backup brings back the enables you had.
* **The unit can start during the restore.** An OFF from Home Assistant holds
  a unit without a display only while that enable is on
  ([UNIT_BEHAVIOUR §4.1](references/UNIT_BEHAVIOUR.md#41-on--off)). To keep it off, open the
  remote on/off contact, if your installer has wired a switch to it.
* **Passwords are in clear text** in files made with `--include-passwords`. Do
  not attach such a file to an issue. On Linux and macOS only your own user can
  read it; a copy may lose that protection.
