"""Entry point for AntoRest application."""
import os
import sys
import time
import datetime
import logging
import threading

# Kivy configuration before import
os.environ["KIVY_LOG_MODE"] = "MIXED"
os.environ["KIVY_CLOCK"] = "free_only"

import kivy
from kivy.config import Config

# Kivy configuration that must happen right after import
kivy.require('2.3.1')
from .config import ico_path
Config.set('kivy', 'window_icon', ico_path)
Config.set('graphics', 'width', '1280')
Config.set('graphics', 'height', '720')
Config.set('input', 'mouse', 'mouse,multitouch_on_demand')

# Kivy modules
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.button import Button
from kivy.core.window import Window
from kivy.graphics import Rectangle
from kivy.uix.textinput import TextInput
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.bubble import Bubble, BubbleContent, BubbleButton
from kivy.properties import ListProperty, StringProperty, NumericProperty

# Internal package modules
from . import config, driver

logger = logging.getLogger(__name__)

#========================= Custom Widgets and Layouts =========================
class Header(BoxLayout):
    """ Header with logo and insignia """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Define appearance
        self.orientation = "vertical"
        self.size_hint = [1, 0.45]

        # Build the header section
        insignia = Image(source=config.insignia_path,
                         size_hint=[1, 0.35])
        logo = Image(source=config.animated_logo_path,
                     fit_mode="contain",
                     anim_delay=0.67)

        self.add_widget(insignia)
        self.add_widget(logo)


class ButtonsLayout(BoxLayout):
    """ Menu that shows on app startup """
    
    # Geometry
    size_hint = [0.8, 0.40]
    pos_hint = {'center_x':.5}
    orientation = "horizontal"
    spacing = 50

    # State to keep
    driver_status = None
    dl_thread = None
    timer_status = None
    booking_thread = None
    booking_thread_killswitch = False

    def __init__(self, driver_status, timer_status, *args, **kwargs):

        # Kivy Properties to alter text of labels in other layouts
        self.driver_status = driver_status
        self.timer_status = timer_status

        super().__init__(*args, **kwargs)

        # Register events to propagate to main App class
        self.register_event_type('on_toggle_menu')
        self.register_event_type('on_schedule_booking')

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
        book_btn.bind(on_press=self.schedule_booking)

        # Add buttons in order
        self.add_widget(driver_btn)
        self.add_widget(date_btn)
        self.add_widget(book_btn)

    def toggle_menu(self, *args):
        """ Method to bind to buttons to trigger event dispatch """
        self.dispatch('on_toggle_menu', 0)

    def on_toggle_menu(self, *args):
        """ Event to signal that menu switch should occurr """
        pass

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

    def schedule_booking(self, *args):
        """ Method to bind to buttons to trigger event dispatch """
        self.dispatch('on_schedule_booking')

    def on_schedule_booking(self, *args):
        """ Event to signal booking task should be scheduled / unscheduled """
        pass


class DayBubble(Bubble):
    """ Bubble for day (number) selection """

    # Geometry
    size_hint = [1, 0.30]
    arrow_pos = 'bottom_left'

    # Widget that's going to hold all the buttons
    popup = BubbleContent()

    # Property that holds the selected day
    day_selection = NumericProperty(0)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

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


class MonthBubble(Bubble):
    """ Bubble for month (name) selection """

    # Geometry
    size_hint = [1, 0.30]

    # Widget that's going to hold all the buttons
    popup = BubbleContent()

    # Property that holds the selected month
    mon_selection = StringProperty('')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.build_buttons()
        self.add_widget(self.popup)

    def build_buttons(self):
        for i in range(1, 13):
            btn = BubbleButton(text=config.mese[i])
            btn.bind(on_press=self.extract_mon)
            self.popup.add_widget(btn)

    def extract_mon(self, btn_obj):
        self.mon_selection = btn_obj.text


class DateLayout(BoxLayout):
    """ Menu that replaces main buttons and allows for date selection """

    # Geometry
    orientation = 'vertical'
    spacing = 10
    size_hint = [0.8, 0.40]
    pos_hint = {'center_x': .5, 'top': 0.10}

    # Sections for bubbles and buttons
    bub_section = BoxLayout(orientation = 'horizontal')
    btn_section = BoxLayout(orientation = 'horizontal',
                            spacing = 210)

    # Bubbles that will popup upon the corresponding button press
    day_bub = DayBubble()
    mon_bub = MonthBubble()

    # State
    shown_bub = ''
    selected_date = ''
    date_is_valid = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Events and callbacks
        self.register_event_type('on_toggle_menu')
        self.register_event_type('on_submit_date')
        self.day_bub.bind(day_selection=self.update_day_btn)
        self.mon_bub.bind(mon_selection=self.update_mon_btn)

        # ===== Buttons =====
        # Button to spawn day selection bubble
        day_btn = Button(text="Seleziona il giorno")
        day_btn.name = 'day'
        day_btn.size_hint_y = 0.40
        day_btn.pos_hint = {'top': 1}
        day_btn.bind(on_press=self.show_bub)
        self.btn_section.add_widget(day_btn)

        # Button to spawn month selection bubble
        mon_btn = Button(text='Seleziona il mese')
        mon_btn.name = 'mon'
        mon_btn.size_hint_y = 0.40
        mon_btn.pos_hint = {'top': 1}
        mon_btn.bind(on_press=self.show_bub)
        self.btn_section.add_widget(mon_btn)

        # Button to go back
        back_btn = Button(text="Conferma")
        back_btn.size_hint_y = 0.40
        back_btn.pos_hint = {'top': 1}
        back_btn.bind(on_press=self.submit_date)
        back_btn.bind(on_press=self.toggle_menu)
        self.btn_section.add_widget(back_btn)

        # ===== Sections ======
        self.add_widget(self.bub_section)
        self.add_widget(self.btn_section)

    def update_day_btn(self, obj, value):
        self.close_shown_bub()
        logger.debug(f'day_selection property was updated to {value}')
        self.btn_section.children[2].text = str(value)

    def update_mon_btn(self, obj, value):
        self.close_shown_bub()
        logger.debug(f'mon_selection property was updated to {value}')
        self.btn_section.children[1].text = value

    def toggle_menu(self, *args):
        """ Method to bind to buttons to trigger event dispatch """
        self.dispatch('on_toggle_menu', 0)

    def on_toggle_menu(self, *args):
        """ Event to signal that menu switch should occurr """
        pass

    def close_shown_bub(self):
        if self.shown_bub:
            bub = getattr(self, self.shown_bub)
            self.bub_section.remove_widget(bub)
            self.shown_bub = ''
        pass
    
    def show_bub(self, obj):
        # If a bubble is open, close it
        self.close_shown_bub()

        # Open requested bubble
        if obj.name == 'day':
            bub = self.day_bub
            self.shown_bub = 'day_bub'
        elif obj.name == 'mon':
            bub = self.mon_bub
            self.shown_bub = 'mon_bub'
        else:
            logger.warning('something bad happened with bubbles')

        self.bub_section.add_widget(bub)

    def submit_date(self, obj):
        """ Checks validity of and formats chosen date; dispatches event """
        day = self.day_bub.day_selection
        mon = self.mon_bub.mon_selection
        
        if day == 0:
            return
        
        # Use today's month if it wasn't provided
        now = datetime.datetime.now()
        if mon == '':
            mon = config.mese[now.month]
        
        # Determine if we're crossing to next year
        year = now.year
        mon_number = config.esem[mon]
        if now.month > mon_number:
            year += 1

        # Compute weekday for status string
        try:
            target = datetime.datetime(year, mon_number, day)
            weekday = config.giorno[target.weekday()]
        except ValueError:
            self.selected_date = '[color=FF0000][b]NON VALIDA[/b][/color]'
            self.date_is_valid = False
            self.dispatch('on_submit_date')
            return

        # Date *must* be at least four days from now
        threshold = datetime.datetime(now.year, now.month, now.day, 0)
        dt = datetime.datetime(year, mon_number, day, 0) - threshold
        hours = dt.total_seconds() / (60*60)

        if hours < 96.0:
            date = ' '.join([weekday, str(day), mon, str(year)])
            self.selected_date = '[color=FF0000]' + date \
                                + ' [b]NON VALIDA[/b][/color]'
            self.date_is_valid = False
            self.dispatch('on_submit_date')
            return

        self.date_is_valid = True
        self.selected_date = ' '.join([weekday, str(day), mon, str(year)])
        self.dispatch('on_submit_date')

    def on_submit_date(self, *args):
        """ Event to signal that a date was chosen successfully """
        pass

    def reset_buttons(self):
        """ Method do reset buttons and close bubbles when reopening menu """
        self.date_is_valid = False
        self.close_shown_bub()
        self.btn_section.children[2].text = "Seleziona il giorno"
        self.btn_section.children[1].text = "Seleziona il mese"


class CredsLayout(BoxLayout):
    """ Menu that allows changing credentials """

    # Form layout
    form : BoxLayout
    uname : TextInput
    passw : TextInput
    confirm_btn : Button

    # State
    old_uname : str
    old_passw : str

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ====== Geometry ======
        self.orientation = 'horizontal'
        self.spacing = 100
        self.size_hint = [0.8, 0.40]
        self.pos_hint = {'center_x': .5, 'top': .5}
        #self.padding; self.spacing

        # ====== Initialization of UI elements ======
        self.form = BoxLayout(orientation='vertical', spacing=60)
        self.uname = TextInput(multiline=False, hint_text='Nome utente',
                               background_color=(0,0,0,1),
                               foreground_color=(1,1,1,1),
                               size_hint = [1, None], height=40,
                               write_tab = False)
        self.passw = TextInput(multiline=False, hint_text='Password',
                               background_color=(0,0,0,1),
                               foreground_color=(1,1,1,1),
                               size_hint = [1, None], height=40,
                               write_tab = False)
        self.confirm_btn = Button(text='Conferma', size_hint = [.35, .35],
                                  pos_hint={'y':.06})

        # ====== Layout ======
        self.form.add_widget(self.uname)
        self.form.add_widget(self.passw)
        self.add_widget(self.form)
        self.add_widget(self.confirm_btn)

        # ====== Events ======
        self.register_event_type('on_submit')
        self.confirm_btn.bind(on_release=self.submit)
        self.uname.bind(on_text_validate=self.move_on)
        self.passw.bind(on_text_validate=self.move_on)

        # ====== Logic ======
        self.read_old_creds()

    def read_old_creds(self):
        """Read old credentials and add them to input fields hint text"""
        path = config.creds_path
        if not os.path.exists(path):
            return False
        else:
            with open(path, 'r') as f:
                self.old_uname = f.readline().strip()
                self.old_passw = f.readline().strip()
            self.uname.hint_text = ('Nome utente' +
                                    f' (corrente: {self.old_uname})')
            self.passw.hint_text = ('Nome utente' +
                                    f' (corrente: {self.old_passw})')
            return True

    def store_creds(self):
        with open(config.creds_path, 'w') as f:
            f.write(self.uname.text + '\n')
            f.write(self.passw.text)

    def are_creds_filled(self) -> bool:
        if self.uname.text and self.passw.text:
            return True
        return False

    def submit(self, *args):
        """ Method that executes logic when forms are submitted """
        if not self.are_creds_filled():
            logger.info('attempt to submit empty input fields')
            return
        self.store_creds()
        logger.info('new credentials accepted and written to file')
        self.dispatch('on_submit')

    def on_submit(self):
        """ Event that signals RootLayout to switch back UI """
        pass

    def move_on(self, *args):
        if not self.passw.focus:
            self.passw.focus = True
        else:
            self.submit()


class LabelsLayout(GridLayout):
    """ Menu that shows status of various App functions """

    # Geometry
    rows=1
    size_hint = [1, 0.15]

    # Labels to show state to user
    driver_l = Label(text="[b]ChromeDriver[/b]: Non controllato",
                         markup=True)
    date_l = Label(text="Nessuna data selezionata", markup=True)
    timer_l = Label(text="Nessuna operazione programmata", markup=True)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.add_widget(self.driver_l)
        self.add_widget(self.date_l)
        self.add_widget(self.timer_l)


class RootLayout(BoxLayout):
    """ Main layout that holds all widgets of the window """

    # Geometry TODO: fix this class-level shit
    orientation = 'vertical'

    # Properties to display status on labels
    driver_status = StringProperty('')
    date_status = StringProperty('')
    timer_status = StringProperty('')

    # Sections of main UI
    header : Header
    buttons : ButtonsLayout
    date : DateLayout
    labels : LabelsLayout

    # Controller that will handle the interactions with Selenium
    controller : driver.Controller

    # Other control state
    dl_thread : threading.Thread | None
    curr_layout : str
    task_is_scheduled = False
    target_date : datetime.datetime | None

    # Instance of control class to manage threading of driver routines
    controller : driver.Controller

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Initializations
        self.header = Header()
        self.buttons = ButtonsLayout(self.driver_status, self.timer_status)
        self.date = DateLayout()
        self.labels = LabelsLayout()
        self.creds = CredsLayout()
        self.controller = driver.Controller(self)
        self.dl_thread = None
        self.curr_layout = 'buttons'
        self.target_date = None

        # Background graphics
        with self.canvas.before:
            self.rekt = Rectangle(size=self.size, pos=self.pos,
                      source=config.background_path)
        self.bind(pos=self.update_background, size=self.update_background)

        # Bindings for buttons that interact at RootLayout level
        self.buttons.bind(on_toggle_menu=self.toggle_date_layout)
        self.buttons.bind(on_schedule_booking=self.toggle_task_scheduled)
        self.date.bind(on_toggle_menu=self.toggle_date_layout)
        self.date.bind(on_submit_date=self.set_target_date)
        self.creds.bind(on_submit=self.toggle_creds_menu)

        # Add UI sections
        self.add_widget(self.header)
        self.add_widget(self.buttons)
        self.add_widget(self.labels)

    # Events tied to Kivy properties
    def on_driver_status(self, obj, value):
        self.labels.driver_l.text = f"[b]ChromeDriver[/b]: {value}"
    def on_task_status(self, obj, value):
        self.labels.date_l.text = f"{value}"
    def on_timer_status(self, obj, value):
        self.labels.timer_l.text = f"[b]Operazione tra[/b]: {value}"

    # Easy handle to reset lable text
    def reset_timer_l(self):
        self.labels.children[0].text = "Nessuna operazione programmata"

    # Toggle between main buttons and date selection layouts
    def toggle_date_layout(self, *args):
        if self.task_is_scheduled:
            return

        if self.curr_layout == 'buttons':
            self.curr_layout = 'date'
            self.date.reset_buttons()
            self.remove_widget(self.buttons)
            self.add_widget(self.date, 1)
        elif self.curr_layout == 'date':
            self.curr_layout = 'buttons'
            self.remove_widget(self.date)
            self.add_widget(self.buttons, 1)
        else:
            logger.error('error in RootLayout.toggle_date_layout()')

    # Toggle between main buttons and credentials menu
    def toggle_creds_menu(self, *args):
        if self.curr_layout == 'creds':
            logger.info('switching back to buttons layout')
            self.curr_layout = 'buttons'
            self.remove_widget(self.creds)
            self.add_widget(self.buttons, 1)
        elif self.curr_layout == 'buttons':
            logger.info('switching to creds menu')
            self.curr_layout = 'creds'
            self.remove_widget(self.buttons)
            self.add_widget(self.creds, 1)
            self.creds.read_old_creds()

            # reset state since we didn't schedule anything
            self.task_is_scheduled = False
            self.buttons.children[0].text = 'Prenota!'
            self.timer_status = 'Nessuna operazione programmata'
        else:
            logger.error('unexpected state in RootLayout.toggle_creds_menu()')

    # Schedule booking task, but if one's already scheduled, unschedule it
    def toggle_task_scheduled(self, *args):

        # Make sure chromedriver is present
        if not os.path.exists(config.driver_path):
            self.buttons.update_chromedriver()

        # If the selected date isn't valid, no-op
        if not self.date.date_is_valid:
            logger.error('attempt to schedule booking for non-valid date')
            return
        
        # if creds_check_th is running, no-op so it can finish
        thread = self.controller.threads.get('creds_check', None)
        if thread is not None and thread.is_alive():
            logger.warning('creds_check in progress: ignoring...')
            return
        
        if self.task_is_scheduled:
            self.task_is_scheduled = False
            self.buttons.children[0].text = 'Prenota!'
            self.controller.unschedule_task()
            self.reset_timer_l()
        else:
            self.task_is_scheduled = True
            self.buttons.children[0].text = 'Annulla prenotazione'
            self.controller.schedule_task()

    def set_target_date(self, *args):
        # Change label text
        text = '[b]Data impostata:[/b] ' + self.date.selected_date
        self.labels.date_l.text = text

        # Create datetime object based on date
        if not self.date.date_is_valid:
            self.target_date = None
            return
        coordinates = self.date.selected_date.split()
        self.target_date = datetime.datetime(int(coordinates[3]),
                                             config.esem[coordinates[2]],
                                             int(coordinates[1]))

    def update_background(self, *args):
        """ Resize background image when root layout size or pos changes """
        self.rekt.size = self.size
        self.rekt.pos = self.pos


#============================ AntoRest Application ============================
class AntoRest(App):
    def build(self):
        self.root = RootLayout()
        Window.bind(on_request_close=self.on_request_close)
        return self.root
    
    def on_start(self):
        pass

    def on_request_close(self, *args):
        logger.info('caught window close event')
        self.root.controller.unschedule_task()
        self.stop()
        return True


#================================= Entrypoint =================================
def run():
    libs = ("requests", "urllib3", "urllib3.connectionpool")
    config.root_logger(debug=True, path=config.get_logs_path(),
                       include_kivy=True)
    config.disable_libs_logs(libs)
    config.setup_local_data()

    antorest = AntoRest()
    antorest.run()


if __name__ == "__main__":
    pass