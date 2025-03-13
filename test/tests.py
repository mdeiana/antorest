import os
import logging

from antorest import antorest, config, driver

def driver_download_test_full(test_dir:str = None):
    import shutil
    logger = logging.getLogger('driver_dl')
    
    if not test_dir:
        logger.critical('download directory was not specified')
        return

    # setup directories
    driver_dir = os.path.join(test_dir, 'chromedriver-win64')
    if not os.path.exists(test_dir):
        os.mkdir(test_dir)
    if os.path.exists(driver_dir):
        shutil.rmtree(driver_dir)
        logger.debug(f'removed {os.path.split(driver_dir)[1]}')

    # test automatic download
    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')
    
    # test when files exist
    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')
    
    # test when version is old
    with open(os.path.join(test_dir, 'chromedriver-win64', 'version.txt'), \
            'w') as f:
        f.write('lmao')

    logger.info(f'driver is in: {driver.download_chromedriver(test_dir)}')

def gui_init_test():
    import kivy
    class test_app():
        pass

    pass

if __name__ == '__main__':
    # setup logging
    log_path = os.path.join(config.logs_dir, 'tests_log.txt')
    config.root_logger(debug=True, path=log_path)
    logging.info('logging setup; starting')

    # tests
    test_dir = config.data_dir
    # driver_download_test_full(test_dir)


    logging.info('tests finished')
else:
    print("Why the heck did you import this module?")


"""
Section to store old tests that only work in other modules so they're clean

# antorest.py
def size_test() -> Widget:
    root = BoxLayout(orientation="vertical") # will need size_hint
    insignia = Label(text="AntoRest", size_hint=[1,0.2])
    logo = Image(source=config.logo_dir)

    root.add_widget(insignia)
    root.add_widget(logo)
    insignia.size_hint = [0.1, 1.1]
    insignia.size_hint = [1, 0.05]
    return root

def button_test() -> Widget:
    layout = AnchorLayout(anchor_x="center", anchor_y="top")
    button = Button(text="Download ChromeDriver",
                    size_hint_x=0.25,
                    size_hint_y=0.1)
    button.bind(on_press=lambda x:
                            driver.download_chromedriver(config.data_dir))
    layout.add_widget(button)
    return layout
"""