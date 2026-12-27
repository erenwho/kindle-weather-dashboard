# Kindle Paperwhite 4 (10th Gen, FW `5.16.2.1`) Setup Guide

## 1. Keep Airplane Mode ON Until Jailbroken
Do not connect to Wi-Fi until after Step 3 (`renameotabin`) so Amazon does not auto-update your firmware.

## 2. Jailbreak & Post-Jailbreak Essentials
Follow the official guide for **Kindle Paperwhite 4 (`5.16.2.1`)** at [kindlemodding.org](https://kindlemodding.org/):
1. Connect with a **data-capable micro-USB cable** (Kindle displays **USB Drive Mode**).
2. Run **LanguageBreak** for `5.16.2.1`.
3. Install **Universal Hotfix**, **MRPI**, **KUAL (coplate)**, **FBInk**, and **renameotabin** (blocks OTA updates).
4. Once `renameotabin` is active, you can safely turn **Airplane Mode OFF** and reconnect to Wi-Fi.

## 3. Install This Weather Dashboard Extension
1. Connect your Kindle over USB.
2. Copy the entire `kindle/extensions/weather_dashboard` folder into your Kindle's `extensions/` directory so the path on the Kindle is:
   `extensions/weather_dashboard/config.xml`
3. Safely eject and unplug the Kindle.

## 4. Launch from KUAL
1. Open **KUAL** from your Kindle library.
2. Tap **Weather Dashboard**:
   - **Test Refresh Once** — quick test to verify Wi-Fi + image display.
   - **Start 30m Dashboard (Standard)** — landscape with USB port on one side.
   - **Start 30m Dashboard (Flipped 180)** — landscape flipped 180° if you prefer standing it the other way.
   - **Stop Dashboard & Restore Kindle UI** — exits dashboard mode (or hold the power button to reboot back to normal Kindle UI anytime).
