"""
Defines global variables such as paths for user data.
Additionally, handles configuration of the Python builtin `logging` system.
"""

import os
import sys
import glob
import shutil
import logging
import platformdirs
from kivy.resources import resource_add_path
from kivy.logger import Logger as kivy_logger
from datetime import date, datetime, timedelta

appname = "AntoRest"
__version__ = '0.9.0'

# User data directories
data_dir = platformdirs.user_data_dir(appname, False)
driver_dir = os.path.join(data_dir, 'chromedriver-win64')
logs_dir = os.path.join(data_dir, 'logs')
img_dir = os.path.join(data_dir, 'img')

# File paths
driver_path = os.path.join(driver_dir, 'chromedriver.exe')
creds_path = os.path.join(data_dir, 'credentials.txt')
logo_path = os.path.join(img_dir, 'static_logo.png')
animated_logo_path = os.path.join(img_dir, 'animated_logo.zip')
ico_path = os.path.join(img_dir, "static_logo.ico")
insignia_path = os.path.join(img_dir, "insignia.png")
background_path = os.path.join(img_dir, "background.png")
version_file_path = os.path.join(data_dir, 'version.txt')
logs_path = ''

# Dictionaries for date manipulation
mese = {1:'Gennaio', 2:'Febbraio', 3:'Marzo', 4:'Aprile', 5:'Maggio',
        6:'Giugno', 7:'Luglio', 8:'Agosto', 9:'Settembre', 10:'Ottobre',
        11:'Novembre', 12:'Dicembre'}
esem = {v: k for k, v in mese.items()}
giorno = {0:'Lunedì', 1:'Martedì', 2:'Mercoledì', 3:'Giovedì', 4:'Venerdì',
          5:'Sabato', 6:'Domenica'}

# make sure directories exist
for dir in [data_dir, driver_dir, logs_dir, img_dir]:
    os.makedirs(dir, exist_ok=True)

def handle_exception(exc_type, exc_value, exc_traceback):
    """sys.excepthook overwrite to allow for logging of stacktrace to file"""
    if not issubclass(exc_type, KeyboardInterrupt):
        logging.getLogger().critical(
            "Uncaught exception occurred:", 
            exc_info=(exc_type, exc_value, exc_traceback)
        )
    sys.__excepthook__(exc_type, exc_value, exc_traceback)

# setup root logger
def root_logger(debug:bool = False, path:str = '', force:bool = False,
                include_kivy:bool = False):
    if debug:
        level = logging.DEBUG
    else:
        level = logging.WARNING
    assert force in (True, False), "`force` argument must be bool"

    format_string = '%(levelname)s:%(name)s:\t%(message)s'
    logging.basicConfig(force=force, level=level, format=format_string)

    handler = logging.FileHandler(os.path.abspath(path))
    formatter = logging.Formatter(format_string)
    handler.setFormatter(formatter)
    
    if path:
        logging.getLogger().addHandler(handler)
        if include_kivy:
            kivy_logger.addHandler(handler) # BUG: doesn't work for some reason

    # make sure crash stack traces are included in logs
    sys.excepthook = handle_exception

# some libraries output logging, this disables them in batch
def disable_libs_logs(names:tuple[str, ...] = ()) -> int:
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

def get_logs_path() -> str:
    global logs_path
    today = date.today()
    date_strf = today.strftime('%y-%m-%d')
    i = 1
    culled = 0

    # clean up logs older than 14 days
    two_weeks_ago = today - timedelta(days=14)
    search_pattern = os.path.join(logs_dir, "*.txt")
    for file_path in glob.glob(search_pattern):
        filename_without_ext = os.path.splitext(os.path.basename(file_path))[0]

        try:
            date_part = filename_without_ext.split("_")[0]
            file_date = datetime.strptime(date_part, '%y-%m-%d').date()

            if file_date < two_weeks_ago:
                os.remove(file_path)
                culled += 1

        except (ValueError, IndexError):
            continue  # skip files that do not match log naming format
    if culled:
        logging.getLogger().info(f'culled {culled} old log files')

    while True:
        logs_path = os.path.join(logs_dir, f"{date_strf}_{i}.txt")
        if not os.path.exists(logs_path):
            break
        i += 1
        
    return logs_path

def setup_local_data():
    # assert dev environment
    temp_dir = getattr(sys, '_MEIPASS', None)
    if temp_dir:
        resource_add_path(temp_dir)
        source_img_dir = os.path.join(temp_dir, 'img')
    else:
        project_src_dir = os.path.join(os.path.dirname(__file__), os.pardir)
        source_img_dir = os.path.join(project_src_dir, 'img')

    # if version file exists and is equal to source, do nothing
    if os.path.exists(version_file_path):
        with open(version_file_path, 'r') as f:
            curr_version = f.read()
        if curr_version == __version__:
            logging.getLogger().info('versions match')
            return
    
    logging.getLogger().info('versions mismatch, overwriting assets...')
    with open(version_file_path, 'w') as f:
        f.write(__version__)

    for asset in [logo_path, animated_logo_path, ico_path, insignia_path,
                  background_path]:
        filename = os.path.basename(asset)
        source_path = os.path.join(source_img_dir, filename)
        shutil.copyfile(source_path, asset)
    logging.getLogger().info('... done')