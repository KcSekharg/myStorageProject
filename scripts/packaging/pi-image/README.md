# Raspberry Pi golden image

1. Flash Raspberry Pi OS Lite (64-bit) to SD.
2. Copy `cloud-init.yaml` to the boot partition as `user-data` (or use Pi Imager customisation).
3. On first boot the agent installs from git and enables `crowdstorage-agent.service`.

Build checklist:

```bash
# On the Pi after cloud-init
sudo systemctl status crowdstorage-agent
```

Clone this SD image with `dd` or Raspberry Pi Imager “customise” for fleet rollout.