## Organisation

In order to login to the server, put your key in `~/.ssh/authorized_keys`

* the `scripts` directory contains the usual management scripts
* the `kernel` directory contains the docker installations of the architecture, for `chirpstack`and `thingsboard`. Go in them to get the low level logs.
* the `src` directory contains the repository of the project. In particular the directory `src/wazisense_ecotech/Doc` contains the documentation.

For connecting to a particular equipment (raspberry or wazigate) use scripts/connect-* commands.
