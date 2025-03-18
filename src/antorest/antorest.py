"""Entry point for AntoRest application."""
import os
import sys
import time
import logging
import threading

# Kivy configuration before import
os.environ["KIVY_LOG_MODE"] = "MIXED"
os.environ["KIVY_CLOCK"] = "free_only"

import kivy
from kivy.config import Config

# Kivy configuration that must happen right after import
kivy.require('2.3.1')
from .config import ico_dir
Config.set('kivy', 'window_icon', ico_dir)
Config.set('graphics', 'width', '1280')
Config.set('graphics', 'height', '720')

# Kivy modules
from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.properties import ListProperty, StringProperty

from . import config, driver

logger = logging.getLogger(__name__)

class RootLayout(BoxLayout):

    # properties to display status on labels
    driver_status = StringProperty('')
    task_status = StringProperty('')
    timer_status = StringProperty('')

    # other control state
    dl_thread: threading.Thread = None
    curr_view = 'buttons'

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        # background graphics
        # with self.canvas:
        #   ...

        # build and resize header
        header = self.build_header()
        header.size_hint = [1, 0.40]
        self.add_widget(header)

        # build and resize buttons
        self.buttons = self.build_buttons()
        self.buttons.size_hint = [0.8, 0.40]
        self.buttons.pos_hint = {'center_x':.5}
        self.add_widget(self.buttons)

        # build alternative layout for data selection
        self.date_view = self.build_date_view()
        self.date_view.size_hint = [0.8, 0.40]
        self.date_view.pos_hint = {'center_x':.5}

        # build and resize status labels
        self.labels = self.build_status_lables()
        self.labels.size_hint = [1, 0.20]
        self.add_widget(self.labels)
                
               
    def build_header(self) -> BoxLayout:
        root = BoxLayout(orientation="vertical")
        insignia = Label(text="AntoRest", size_hint=[1,0.2])
        logo = Image(source=config.logo_dir, fit_mode="contain")

        root.add_widget(insignia)
        root.add_widget(logo)
        return root
    
    def build_buttons(self) -> GridLayout:
        #root = GridLayout(rows=1)
        root = BoxLayout(orientation="horizontal", spacing=50)
        driver_btn = Button(text="Aggiorna ChromeDriver",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        date_btn = Button(text="Scegli la data",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        book_btn = Button(text="Prenota!",
                          size_hint = [0.5, 0.5],
                          pos_hint = {'top': 0.75})

        log_fn = lambda x: logger.debug(f'{x.text} button pressed')
        driver_btn.bind(on_press=log_fn)
        driver_btn.bind(on_press=self.update_chromedriver)
        date_btn.bind(on_press=log_fn)
        date_btn.bind(on_press=self.toggle_date_view)
        book_btn.bind(on_press=log_fn)

        root.add_widget(driver_btn)
        root.add_widget(date_btn)
        root.add_widget(book_btn)
        return root
    
    def build_date_view(self) -> GridLayout:
        root = BoxLayout(orientation='horizontal')
        dummy_btn = Button(text="I'm new! Yay! :D")
        dummy_btn.bind(on_press=self.toggle_date_view)
        root.add_widget(dummy_btn)
        return root
    
    def build_status_lables(self) -> GridLayout:
        root = GridLayout(rows=1)
        driver_l = Label(text="[b]ChromeDriver[/b]: Non controllato",
                         markup=True)
        task_l = Label(text="Nessuna operazione programmata", markup=True)
        timer_l = Label(text="Operazione tra: ", markup=True)

        root.add_widget(driver_l)
        root.add_widget(task_l)
        root.add_widget(timer_l)
        return root

    # Events tied to Kivy properties
    def on_driver_status(self, obj, value):
        self.labels.children[2].text = f"[b]ChromeDriver[/b]: {value}"
    def on_task_status(self, obj, value):
        self.labels.children[1].text = f"{value}"
    def on_timer_status(self, obj, value):
        self.labels.children[0].text = f"Operazione tra: {value}"

    def toggle_date_view(self, *args):
        if self.curr_view == 'buttons':
            self.curr_view = 'date'
            self.remove_widget(self.buttons)
            self.add_widget(self.date_view, 1)
        elif self.curr_view == 'date':
            self.curr_view = 'buttons'
            self.remove_widget(self.date_view)
            self.add_widget(self.buttons, 1)

    # Interface to manage threading of driver.download_chromedriver
    def update_chromedriver(self, *args):
        if self.dl_thread is not None and self.dl_thread.is_alive():
            logger.debug('another download thread is active: ignoring '\
                         +'button press...')
            return

        self.dl_thread = threading.Thread(target=driver.download_chromedriver,
                                            args=(config.data_dir,
                                              self.property('driver_status'),
                                              self))
        self.dl_thread.start()


class AntoRest(App):
    def build(self):
        return RootLayout()
    
    def on_start(self):
        pass

def run():
    libs = ("requests", "urllib3", "urllib3.connectionpool")
    config.root_logger(debug=True, path='')
    config.disable_libs_logs(libs)

    antorest = AntoRest()
    antorest.run()

if __name__ == "__main__":
    
    pass