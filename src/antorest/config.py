"""
Defines global variables such as paths for user data.
Additionally, handles configuration of the Python builtin `logging` system.
"""

import os
import logging
import platformdirs

# Constant Values
appname = "AntoRest"
data_dir = platformdirs.user_data_dir(appname, False)
driver_dir = os.path.join(data_dir, 'chromedriver-win64')
driver_path = os.path.join(driver_dir, 'chromedriver.exe')
logs_dir = os.path.join(data_dir, 'logs')

logo_dir = r"C:\Users\mikid\Documents\Projects\AntoRest\image" \
            + r"\static_logo_v2.png"
animated_logo_dir = r"C:\Users\mikid\Documents\Projects\AntoRest\image" \
                    +r"\antorest_animated_logo_v2.zip"
ico_dir = r"C:\Users\mikid\Documents\Projects\AntoRest\image" \
            + r"\static_logo_v2.ico"
insignia_dir = r"C:\Users\mikid\Documents\Projects\AntoRest\image" \
                + r"\insignia_2.png"
background_dir = r"C:\Users\mikid\Documents\Projects\AntoRest\image" \
                    + r"\background_v1.png"

# Dictionaries for date manipulation
mese = {1:'Gennaio', 2:'Febbraio', 3:'Marzo', 4:'Aprile', 5:'Maggio',
        6:'Giugno', 7:'Luglio', 8:'Agosto', 9:'Settembre', 10:'Ottobre',
        11:'Novembre', 12:'Dicembre'}
esem = {v: k for k, v in mese.items()}
giorno = {0:'Lunedì', 1:'Martedì', 2:'Mercoledì', 3:'Giovedì', 4:'Venerdì',
          5:'Sabato', 6:'Domenica'}

# make sure directories exist
if not os.path.exists(data_dir):
    os.mkdir(data_dir)
if not os.path.exists(driver_dir):
    os.mkdir(driver_dir)
if not os.path.exists(logs_dir):
    os.mkdir(logs_dir)

# setup root logger
def root_logger(debug:bool = False, path:str = '', force:bool = False):
    if debug:
        level = logging.DEBUG
    else:
        level = logging.WARNING
    assert force in (True, False), "`force` argument must be bool"

    format_string = '%(levelname)s:%(name)s:\t%(message)s'
    logging.basicConfig(force=force, level=level, format=format_string)

    if path:
        handler = logging.FileHandler(os.path.abspath(path))
        formatter = logging.Formatter(format_string)
        handler.setFormatter(formatter)
        logging.getLogger().addHandler(handler)

# some libraries output logging, this disables them in batch
def disable_libs_logs(names:tuple[str] = ()) -> int:
    assert isinstance(names, tuple)
    n = 0
    existing_loggers = logging.Logger.manager.loggerDict.keys()
    for name in names:
        if name in existing_loggers:
            logging.getLogger(name).disabled = True
            n += 1
    return n

def disable_libs_logs_recursive(names) -> int:
    assert isinstance(names, tuple), "names must be given in tuple"
    n = 0
    existing_loggers = logging.Logger.manager.loggerDict.keys()
    for logger_name in existing_loggers:
        for name in names:
            if name in logger_name:
                logging.getLogger(logger_name).disabled = True
                n += 1
    return n