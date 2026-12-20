<!--
SPDX-FileCopyrightText: 2021 Katie Mulliken <katie@mulliken.net>

SPDX-License-Identifier: Apache-2.0
-->

![Buy me a coffee](https://img.buymeacoffee.com/button-api/?emoji=&slug=seckatie&button_colour=BD5FFF&font_colour=ffffff&font_family=Cookie&outline_colour=000000&coffee_colour=FFDD00)


# Home Assistant - Wyze Integration

This is a custom component to allow control of various Wyze devices in Home Assistant using the unofficial API. Please
note this mimics the Wyze app and therefore access may be cut off at anytime.

### Highlights of what **WyzeApi** can do

* Control Wyze Bulbs as lights through HA
* Control Wyze Plugs as switches through HA
* Use Wyze Cameras as motion sensors **NOTE:** Disabled following API usage incident with Wyze
* Turn on and off Wyze Cameras
* Lock, unlock, and view status of lock and door for the Wyze Lock

### Potential Downsides

* This is an unofficial implementation of the api and therefore may be disabled or broken at anytime by WyzeLabs
* ~~***It requires two factor authentication to be disabled on your account***~~ 
* ***Two Factor Authentication is supported as of version 2021.9.2***

## Funding

If you like what I have done here and want to help I would recommend that you firstly look into supporting Home
Assistant. You can do this by purchasing some swag from their [store](https://teespring.com/stores/home-assistant-store)
or paying for a Nabu Casa subscription. None of this could happen without them.

After you have done that if you feel like my work has been valuable to you I welcome your support through BuyMeACoffee or Github Sponsers in the right hand menu.

## Requirements

Home Assistant **2026.11.0 or newer**. HACS installs the Wyze library
automatically.

See [what changed in 0.1.44](RELEASE_NOTES.md) before updating.

## Installation (HACS) - Highly Recommended

1. Have HACS installed, this will allow you to easily update
2. Add [https://github.com/SecKatie/ha-wyzeapi](https://github.com/SecKatie/ha-wyzeapi) as a custom
   repository as Type: Integration
3. Click install under "Wyze Bulb and Switch Api Integration" in the Integration tab
4. Restart HA
5. Navigate to _Integrations_ in the config interface.
6. Click _ADD INTEGRATION_
7. Search for _Wyze Home Assistant Integration_
   **NOTE:** If _Wyze Home Assistant Integration_ does not appear, hard refresh the browser (ctrl+F5) and search again
9. Enter your email, password, keyid & apikey when prompted.
   **NOTE:** If you do not know how to generate your keyid & apikey, please see the following official Wyze documentation: [Creating an API Key](https://support.wyze.com/hc/en-us/articles/16129834216731-Creating-an-API-Key)
10. Click _SUBMIT_ and profit!

## Usage

* Entities will show up as `light.<friendly name>`, `switch.<friendly name>`, `binary_sensor.<friendly name>`
  or `lock.<friendly name>` for example (`light.livingroom_lamp`).
* Instructions for interacting with lights can be found here: https://www.home-assistant.io/integrations/light/
    * Switches: https://www.home-assistant.io/integrations/switch/
    * Camera motion sensors: https://www.home-assistant.io/integrations/binary_sensor/

## Contributing

The default development environment uses Python 3.14.2 or newer (below 3.15)
and Home Assistant 2026.11.0. Compatibility CI tests the minimum supported HA
version with only the manifest requirements, the way HACS installs it.

* For development contributions please join our IRC channel #wyzeapi on Libre.Chat
* For instructions on intercepting data from the Wyze app see: https://mulliken.net/p/intercepting-pinned-tls-connections-on-android/

## Support

If you need help with anything then please connect with the community!

* Visit us on IRC at librechat in the #wyzeapi channel!
* Visit the discussions tab on this repo
* For bugs or feature requests create an issue
* Check out the [wiki](https://github.com/SecKatie/ha-wyzeapi/wiki)!

## Reporting an Issue

1. Setup your logger to print debug messages for this component by adding this to your `configuration.yaml`:
    ```yaml
    logger:
     default: warning
     logs:
       custom_components.wyzeapi: debug
       wyzeapy: debug
    ```
2. Restart HA
3. Verify you're still having the issue
4. File an issue in this Github Repository (being sure to fill out every provided field)



## Lyons scale fork

This branch is based on upstream Home Assistant integration 0.1.44 and subsequent
upstream main changes. It retains upstream's rejected-token reauthentication and
rate-limit handling, and adds an on-demand **Reconfigure** action to the existing
Wyze entry. Enter the same account with its current password, Key ID and API key,
and complete 2FA if prompted. Credentials are committed only after sign-in
succeeds. No entry or entity needs to be removed.

Scale support adapts [armedad's integration PR #895](https://github.com/SecKatie/ha-wyzeapi/pull/895)
and [library PR #311](https://github.com/SecKatie/wyzeapy/pull/311). The fork pins
its companion library to a specific commit. It keeps the previous fork's
`<scale MAC>.<member ID>.<metric>` identity and existing measurement units.
It adds a last-measured timestamp, a Refresh button, and optional protein, BMR
and heart-rate entities. No history import, entity rename, or recorder migration
is performed.

### First live upgrade

1. Verify HA Core is at least 2026.11. Make a backup that includes the Wyze
   integration, entity registry and history (backup the recorder database
   separately if it is external). Record your current scale entity IDs and
   exact installed Wyze fork revision; don't remove the config entry or devices.
2. Install this revision of the **Lyons fork** over the existing custom
   integration and restart HA. Use **Settings → Devices & services → Wyze →
   ⋮ → Reconfigure** on the existing entry if the credentials need replacing.
3. Compare the existing scale entity IDs and pre-upgrade History with your
   snapshot. Use Refresh and verify a new reading lands on the same entity.
   If setup fails or an existing entity changes, stop and roll back the
   integration/companion dependency; don't delete the entity or clear history.
