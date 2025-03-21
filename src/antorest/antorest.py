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
from kivy.uix.bubble import Bubble, BubbleContent, BubbleButton
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.properties import ListProperty, StringProperty, NumericProperty

from . import config, driver

logger = logging.getLogger(__name__)

class Header(BoxLayout):
    """ Header with logo and insignia """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Define appearance
        self.orientation = "vertical"
        self.size_hint = [1, 0.40]
        #self.pos_hint

        # Build the header section
        insignia = Label(text="AntoRest", size_hint=[1,0.2])
        logo = Image(source=config.animated_logo_dir,
                     fit_mode="contain",
                     anim_delay=0.75)

        self.add_widget(insignia)
        self.add_widget(logo)


class ButtonsLayout(BoxLayout):
    """ Menu that shows on app startup """

    # state to keep
    dl_thread = None
    driver_status = None

    def __init__(self, driver_status, *args, **kwargs):
        self.driver_status = driver_status
        super().__init__(*args, **kwargs)

        # Define appearance
        self.size_hint = [0.8, 0.40]
        self.pos_hint = {'center_x':.5}
        self.orientation = "horizontal"
        self.spacing = 50

        # Register events to propagate to main App class
        self.register_event_type('on_toggle_menu')

        # Build buttons
        driver_btn = Button(text="Aggiorna ChromeDriver",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        driver_btn.bind(on_press=self.update_chromedriver)

        date_btn = Button(text="Scegli la data",
                            size_hint = [0.5, 0.5],
                            pos_hint = {'top': 0.75})
        date_btn.bind(on_press=self.toggle_menu)

        book_btn = Button(text="Prenota!",
                          size_hint = [0.5, 0.5],
                          pos_hint = {'top': 0.75})

        # Add buttons in order
        self.add_widget(driver_btn)
        self.add_widget(date_btn)
        self.add_widget(book_btn)

    def on_toggle_menu(self, *args):
        """ Event to signal that menu switch should occurr """
        pass

    def toggle_menu(self, *args):
        """ Method to bind to buttons to trigger event dispatch """
        self.dispatch('on_toggle_menu', 0)

    def update_chromedriver(self, *args):
        """ Interface to manage threading of driver.download_chromedriver """
        
        if self.dl_thread is not None and self.dl_thread.is_alive():
            logger.debug('another download thread is active: ignoring '\
                         +'button press...')
            return

        self.dl_thread = threading.Thread(target=driver.download_chromedriver,
                                            args=(config.data_dir,
                                              self.driver_status,
                                              self.parent))
        self.dl_thread.start()


class DayBubble(Bubble):
    """ Bubble for day (number) selection """

    # Widget that's going to hold all the buttons
    popup = BubbleContent()

    # Property that hold the selected day
    day_selection = NumericProperty(0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        #size_hint = ...
        #pos_hint = ...

        self.build_buttons()
        self.add_widget(self.popup)

    def build_buttons(self):
        for i in range(1, 32):
            btn = BubbleButton(text=str(i))
            btn.bind(on_press=self.extract_day)
            self.popup.add_widget(btn)

    def extract_day(self, btn_obj):
        day = int(btn_obj.text)
        self.day_selection = day


class DateLayout(BoxLayout):
    """ Menu that replaces main buttons and allows for date selection """

    # Geometry
    orientation = 'vertical'
    size_hint = [0.8, 0.40]
    pos_hint = {'center_x': .5}

    # Sections for bubbles and buttons
    bub_section = BoxLayout()
    btn_section = BoxLayout(orientation='horizontal')

    # Bubbles that will popup upon the corresponding button press
    day_bub = DayBubble()

    # State
    shown_bub = ''

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Events and callbacks
        self.register_event_type('on_toggle_menu')
        self.day_bub.bind(day_selection=self.test)

        # Button to spawn day selection bubble
        day_btn = Button(text="Seleziona il giorno")
        day_btn.bind(on_press=self.show_day_bub)
        self.add_widget(day_btn)

        # Temporary button to go back
        btn = Button(text="Indietro")
        btn.size_hint = [0.25, 0.25]
        btn.bind(on_press=self.toggle_menu)
        self.add_widget(btn)

    def toggle_menu(self, *args):
        """ Method to bind to buttons to trigger event dispatch """
        self.dispatch('on_toggle_menu', 0)

    def on_toggle_menu(self, *args):
        """ Event to signal that menu switch should occurr """
        pass

    def show_day_bub(self, obj):
        if not self.shown_bub:
            self.add_widget(self.day_bub)
            self.shown_bub = 'day_bub'
        else:
            try:
                bub = getattr(self, self.shown_bub)
                self.remove_widget(bub)
                self.shown_bub = ''
            except AttributeError:
                logger.log('something got messed up fam')

    def test(self, obj, value):
        logger.debug(f'day property was updated: {value}')


class LabelsLayout(GridLayout):
    """ Menu that shows status of various App functions """

    driver_l = Label(text="[b]ChromeDriver[/b]: Non controllato",
                         markup=True)
    data_l = Label(text="Nessuna data selezionata", markup=True)
    timer_l = Label(text="Nessuna operazione programmata", markup=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.rows=1
        self.size_hint = [1, 0.20]

        self.add_widget(self.driver_l)
        self.add_widget(self.data_l)
        self.add_widget(self.timer_l)


class RootLayout(BoxLayout):
    # properties to display status on labels
    driver_status = StringProperty('')
    task_status = StringProperty('')
    timer_status = StringProperty('')

    # sections of main UI
    header = Header()
    buttons = ButtonsLayout(driver_status)
    date = DateLayout()
    labels = LabelsLayout()

    # other control state
    dl_thread: threading.Thread = None
    curr_layout = 'buttons'

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", **kwargs)

        # Background graphics
        # with self.canvas:
        #   ...

        # Bindings for buttons that interact at RootLayout level
        self.buttons.bind(on_toggle_menu=self.toggle_date_layout)
        self.date.bind(on_toggle_menu=self.toggle_date_layout)

        # Add UI sections
        self.add_widget(self.header)
        self.add_widget(self.buttons)
        self.add_widget(self.labels)

    # Events tied to Kivy properties
    def on_driver_status(self, obj, value):
        self.labels.driver_l.text = f"[b]ChromeDriver[/b]: {value}"
    def on_task_status(self, obj, value):
        self.labels.children[1].text = f"{value}"
    def on_timer_status(self, obj, value):
        self.labels.children[0].text = f"Operazione tra: {value}"

    # Toggle between main buttons and date selection layouts
    def toggle_date_layout(self, *args):
        if self.curr_layout == 'buttons':
            self.curr_layout = 'date'
            self.remove_widget(self.buttons)
            self.add_widget(self.date, 1)
        elif self.curr_layout == 'date':
            self.curr_layout = 'buttons'
            self.remove_widget(self.date)
            self.add_widget(self.buttons, 1)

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