"""Entry point for AntoRest application."""
import os
import sys
import time
import logging

# Kivy needs this environment variable to not interfere with logging
os.environ["KIVY_LOG_MODE"] = "MIXED"
import kivy
from kivy.app import App
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.properties import ListProperty
kivy.require('2.3.1')

from . import config, driver

logger = logging.getLogger(__name__)

class RootLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        # graphics

        # get and resize header
        header = self.build_header()
        header.size_hint = [1, 0.35]
        self.add_widget(header)

        # get and resize buttons

    def build_header(self) -> BoxLayout:
        root = BoxLayout(orientation="vertical") # will need size_hint
        insignia = Label(text="AntoRest", size_hint=[1,0.2])
        logo = Image(source=config.logo_dir)

        root.add_widget(insignia)
        root.add_widget(logo)
        return root
    
    def build_buttons(self) -> GridLayout:
        root = GridLayout(cols=2)
        driver_btn = Button(text="Aggiorna ChromeDriver")
        return root

class AntoRest(App):
    def build(self):
        return RootLayout()
    
    def on_start(self):
        pass

def schedule_job():

    pass

def book_rest():

    pass

def run():
    libs = ("urllib3", "urllib3.connectionpool")
    config.root_logger(debug=True, path='')
    config.disable_libs_logs(libs)

    antorest = AntoRest()
    antorest.run()

if __name__ == "__main__":
    
    pass