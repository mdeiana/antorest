"""Type stubs for kivy.uix.widget - Widget base class."""

from typing import Any, Callable, List, Dict, Optional
from kivy.graphics.instructions import Canvas

class Widget:
    """Base class for all Kivy widgets and layouts.
    
    The Widget class provides the fundamental structure and event-handling
    capabilities for all interactive elements in Kivy. Widgets are event-driven
    and maintain their own graphics representation using a Canvas.
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html
    """
    
    def register_event_type(self, event_type: str) -> None:
        """Register a custom event type with the widget's event dispatcher.
        
        This method registers an event so that it can be dispatched using
        dispatch() and bound to callbacks using bind(). Every custom event
        type must start with the 'on_' prefix and have a matching default
        event handler method defined in the class.
        
        Args:
            event_type (str): Name of the event (must start with 'on_').
                Example: 'on_custom_event'
        
        Returns:
            None
        
        Usage:
            >>> class MyWidget(Widget):
            ...     def __init__(self, **kwargs):
            ...         super().__init__(**kwargs)
            ...         self.register_event_type('on_my_event')
            ...     
            ...     def on_my_event(self):
            ...         pass  # Default event handler
            >>> 
            >>> def callback(widget):
            ...     print('Event fired!')
            >>> 
            >>> w = MyWidget()
            >>> w.bind(on_my_event=callback)
            >>> w.dispatch('on_my_event')
        
        Reference: https://kivy.org/doc/stable/api-kivy.event.html#kivy.event.EventDispatcher.register_event_type
        """
        ...
    
    def bind(self, **kwargs: Any) -> None:
        """Bind callbacks to event types or property changes.
        
        Allows you to attach function callbacks that trigger when events are
        dispatched or when properties change. Multiple callbacks can be bound
        to the same event. Bindings support weak references to methods to avoid
        memory leaks.
        
        Args:
            **kwargs: Event name or property name mapping to callback function.
                For property changes: callback receives (instance, value)
                For custom events: callback receives instance (or custom args)
        
        Returns:
            None
        
        Usage (Property binding):
            >>> def on_size_change(widget, new_size):
            ...     print(f'Size changed to {new_size}')
            >>> widget.bind(size=on_size_change)
        
        Usage (Event binding):
            >>> def on_button_press(widget):
            ...     print('Button pressed!')
            >>> button.bind(on_press=on_button_press)
        
        Reference: https://kivy.org/doc/stable/api-kivy.event.html#kivy.event.EventDispatcher.bind
        """
        ...
    
    def dispatch(self, event_type: str, *args: Any, **kwargs: Any) -> bool:
        """Dispatch an event to all registered callbacks.
        
        Triggers all callbacks that have been bound to the specified event.
        The event propagates through all registered handlers in reverse order
        of binding. If any handler returns True, event propagation stops.
        
        Args:
            event_type (str): Name of the event to dispatch (e.g., 'on_press').
            *args: Positional arguments passed to all callbacks.
            **kwargs: Keyword arguments passed to all callbacks.
        
        Returns:
            bool: True if propagation was stopped by a handler, False otherwise.
        
        Usage:
            >>> class CustomButton(Widget):
            ...     def __init__(self, **kwargs):
            ...         super().__init__(**kwargs)
            ...         self.register_event_type('on_click')
            ...     
            ...     def on_click(self):
            ...         pass
            ...     
            ...     def trigger_click(self):
            ...         self.dispatch('on_click')
        
        Reference: https://kivy.org/doc/stable/api-kivy.event.html#kivy.event.EventDispatcher.dispatch
        """
        ...
    
    parent: Optional['Widget']
    """Reference to the parent widget that contains this widget.
    
    When a widget is added to another widget using add_widget(), the parent
    is automatically set. When removed with remove_widget(), it's set to None.
    The parent maintains this widget in its children list. Access this property
    to traverse the widget tree upward.
    
    Type:
        ObjectProperty (None by default)
    
    Usage:
        >>> widget = MyWidget()
        >>> layout = BoxLayout()
        >>> layout.add_widget(widget)
        >>> print(widget.parent)  # <__main__.BoxLayout object>
        >>> print(layout.children)  # [<__main__.MyWidget object>]
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.parent
    """
    
    children: list
    """List of child widgets contained by this widget.
    
    Holds all widgets that have been added as children via add_widget().
    Manipulating this list directly is discouraged; use add_widget() and
    remove_widget() instead for proper event handling. Widgets are inserted
    at index 0 by default (drawn on top), making event propagation reverse
    the order compared to declaration order.
    
    Type:
        ListProperty (defaults to empty list [])
    
    Usage:
        >>> layout = BoxLayout()
        >>> btn1 = Button(text='First')
        >>> btn2 = Button(text='Second')
        >>> layout.add_widget(btn1)
        >>> layout.add_widget(btn2)
        >>> print(len(layout.children))  # 2
        >>> print(layout.children[0] is btn2)  # True (most recent added)
    
    Warning:
        Don't directly modify this list unless you know the implications for
        event handling and layout updates. Use add_widget() and remove_widget().
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.children
    """
    
    canvas: Canvas
    """Graphics canvas for custom drawing operations.
    
    The Canvas is an InstructionGroup that holds all graphics drawing
    instructions (Color, Rectangle, Line, etc.) to render the widget's
    appearance. Every widget has its own canvas, and you can add drawing
    instructions directly to it using the context manager syntax.
    
    The canvas has three layers:
    - canvas.before: Drawn first (behind everything)
    - canvas: Default layer (widget content)
    - canvas.after: Drawn last (on top of everything)
    
    Type:
        Canvas object (property, not a Property)
    
    Usage:
        >>> from kivy.graphics import Color, Rectangle
        >>> widget = Widget()
        >>> with widget.canvas.before:
        ...     Color(1, 0, 0, 1)  # Red color (RGBA)
        ...     Rectangle(pos=widget.pos, size=widget.size)
    
    Kivy Language (KV) Example:
        ```
        <MyWidget>:
            canvas.before:
                Color:
                    rgba: 0.5, 0.5, 0.5, 1
                Rectangle:
                    pos: self.pos
                    size: self.size
        ```
    
    Reference: https://kivy.org/doc/stable/api-kivy.graphics.html
    """

    size: tuple
    """Size of the widget as (width, height) tuple.

    Represents the dimensions of the widget in pixels. This is a computed property
    that wraps the width and height attributes via ReferenceListProperty, allowing
    you to get/set both dimensions simultaneously as a tuple.

    Type:
        ReferenceListProperty of (width, height)
        Defaults to (100, 100)

    Usage (get):
        >>> widget = Widget()
        >>> w, h = widget.size
        >>> print(f'Widget is {w}x{h}')

    Usage (set):
        >>> widget.size = (200, 150)  # Set width and height together
        >>> # Equivalent to:
        >>> widget.width = 200
        >>> widget.height = 150

    Usage (binding):
        >>> def on_size_change(widget, new_size):
        ...     w, h = new_size
        ...     print(f'Widget resized to {w}x{h}')
        >>> widget.bind(size=on_size_change)

    Usage (KV):
        ```
        Widget:
            size: 300, 200
            # Or dynamic:
            size: self.parent.width * 0.5, 100
        ```

    Note:
        Changing size is subject to layout logic. If the widget is inside a layout
        (BoxLayout, GridLayout, etc.), the layout may override your size settings
        based on size_hint values. To use fixed sizes, set size_hint to None.

    Warning:
        Negative sizes are not supported and will cause errors.

    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.size
    """

    pos: tuple
    """Position of the widget as (x, y) tuple in parent coordinates.

    Represents the position of the widget's bottom-left corner in pixels, relative
    to the parent widget's coordinate system. This is a computed property that wraps
    the x and y attributes via ReferenceListProperty.

    Type:
        ReferenceListProperty of (x, y)
        Defaults to (0, 0)

    Coordinate System:
        - Origin (0, 0) is at the bottom-left of the parent
        - X increases to the right
        - Y increases upward
        - Not affected by rotation or scaling transformations

    Usage (get):
        >>> widget = Widget()
        >>> x, y = widget.pos
        >>> print(f'Widget at ({x}, {y})')

    Usage (set):
        >>> widget.pos = (100, 50)  # Set x and y together
        >>> # Equivalent to:
        >>> widget.x = 100
        >>> widget.y = 50

    Usage (binding - follow parent):
        >>> def keep_centered(widget, new_pos):
        ...     # Update something when position changes
        ...     print(f'Position: {new_pos}')
        >>> widget.bind(pos=keep_centered)

    Usage (KV - absolute positioning in FloatLayout):
        ```
        FloatLayout:
            Button:
                text: 'Fixed position'
                pos: 100, 50
            Button:
                text: 'Dynamic position'
                pos: self.parent.x + 50, self.parent.y + 100
        ```

    Usage (KV - relative positioning with pos_hint):
        ```
        FloatLayout:
            Button:
                text: 'Right edge'
                size_hint: 0.2, 0.3
                pos_hint: {'right': 1, 'top': 1}
                # pos_hint is preferred over pos for responsive layouts
        ```

    Important:
        In layouts like BoxLayout or GridLayout, the pos is controlled by the layout
        and manually setting it will be overridden. Use pos_hint instead for
        layouts that support it.

    Performance Note:
        Binding to pos and performing heavy operations in the callback can impact
        rendering performance, especially if the widget moves frequently.

    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.pos
    """