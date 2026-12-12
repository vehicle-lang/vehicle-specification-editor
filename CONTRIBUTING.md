# Contributor Guide

To get an overview of the project, read the [README](./README.md) file.

## Working locally

### Exectution

Because the application is packaged for PyPi, it may not be obvious how to execute the application from it's source code.   
If the requirements are met the GUI can be launch via running ``python3 -m vehicle_gui`` in the root directory of the repo \
It's advisable to run ``pip install .`` first as this will ensure you have the correct packages installed and that the pygment plugin is present.

### Debugging

To debug the application, run [vehicle_gui/__main__.py](vehicle_gui/__main__.py) directly from your Python debugger.

### Working with a non-published version of Vehicle

The GUI is developed against Vehicle's `dev` branch, which is a submodule in [vehicle/](vehicle/). Fetch it, and install its Python package in your environment in editable mode (this builds Vehicle, which needs GHC and Cabal and takes a few minutes):

```sh
git submodule update --init
pip install -e vehicle/vehicle-python
```

To move to the latest `dev`, run `git submodule update --remote vehicle`, then install it again so that the Haskell part is rebuilt. To use another copy of Vehicle instead, install its `vehicle-python` folder the same way.
