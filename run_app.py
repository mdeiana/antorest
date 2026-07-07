# This file serves as an entrypoint for PyInstaller
# Note that the `antorest` package needs to be installed in the local venv and
#  PyInstaller must be invoked with the `-p src` flag for this to work

from antorest import antorest

if __name__ == '__main__':
    antorest.run()