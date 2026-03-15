"""Type stubs for kivy.uix.button - Button widget."""

from typing import Any, Optional
from kivy.uix.label import Label
from kivy.uix.behaviors.button import ButtonBehavior

class Button(ButtonBehavior, Label):
    """Interactive button widget combining label text with press events.
    
    Button inherits from both ButtonBehavior (for click logic) and Label
    (for text rendering). It provides on_press and on_release events and
    manages its own visual state (normal/pressed).
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.button.html
    """
    
    name: Optional[str]
    """Identifier name for the button widget.
    
    An optional string identifier you can assign to distinguish this button
    from others. Unlike Widget.id (which is Kivy language-specific), name
    is a simple string property that can be used in Python code for searching
    or organizing buttons.
    
    Type:
        StringProperty (defaults to '' or None)
    
    Usage:
        >>> btn = Button(text='Click me', name='submit_btn')
        >>> print(btn.name)  # 'submit_btn'
        >>> if button.name == 'submit_btn':
        ...     print('Found the submit button!')
    
    Note:
        This is distinct from the 'id' property in KV language. The 'name'
        property is accessible in both Python and KV code.
    """
    
    size_hint_x: Optional[float]
    """Horizontal size hint relative to parent layout width.
    
    Controls how much horizontal space this button requests from its parent
    layout. Only layouts like BoxLayout, GridLayout, and FloatLayout respect
    size hints.
    
    - None: Fixed size (use size property instead)
    - 0.0 - 1.0: Proportional to parent (e.g., 0.5 = half parent width)
    - > 1.0: Larger than parent (stretches beyond if space available)
    
    Type:
        NumericProperty (defaults to 1)
    
    Usage (Python):
        >>> btn = Button(text='Half width', size_hint_x=0.5)
        >>> layout.add_widget(btn)
    
    Usage (KV):
        ```
        Button:
            text: 'Fixed width'
            size_hint_x: None
            width: 200  # Use fixed width in pixels
        ```
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.size_hint_x
    """
    
    size_hint_y: Optional[float]
    """Vertical size hint relative to parent layout height.
    
    Controls how much vertical space this button requests from its parent
    layout. Works identically to size_hint_x but for the Y-axis (height).
    
    - None: Fixed size (use size property instead)
    - 0.0 - 1.0: Proportional to parent (e.g., 0.5 = half parent height)
    - > 1.0: Larger than parent (stretches beyond if space available)
    
    Type:
        NumericProperty (defaults to 1)
    
    Usage (Python):
        >>> btn = Button(text='Custom height', size_hint_y=0.3)
        >>> layout.add_widget(btn)
    
    Usage (KV):
        ```
        BoxLayout:
            orientation: 'vertical'
            Button:
                text: 'Top button'
                size_hint_y: 0.3  # 30% of layout height
            Button:
                text: 'Middle button'
                size_hint_y: 0.5  # 50% of layout height
            Button:
                text: 'Bottom button'
                size_hint_y: 0.2  # 20% of layout height
        ```
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.size_hint_y
    """
    
    pos_hint: dict
    """Position hint dictionary for precise widget positioning.
    
    (Note: underscore indicates this is typically internal; use the public
    pos_hint property instead. Included here for completeness.)
    
    Stores key-value pairs controlling position within parent layouts that
    support position hints (FloatLayout, etc.). Keys can be:
    - 'x', 'right', 'center_x': Control horizontal position
    - 'y', 'top', 'center_y': Control vertical position
    
    Values are proportions (0.0 - 1.0) relative to parent dimensions.
    
    Type:
        dict (internal, accessed via pos_hint property)
    
    Usage (preferred - public API):
        >>> btn = Button(pos_hint={'right': 1, 'top': 1})
        >>> layout.add_widget(btn)
        # Button anchored to top-right corner
    
    Usage (KV):
        ```
        FloatLayout:
            Button:
                text: 'Top-right'
                pos_hint: {'right': 1, 'top': 1}
            Button:
                text: 'Center'
                pos_hint: {'center_x': 0.5, 'center_y': 0.5}
            Button:
                text: 'Bottom-left'
                pos_hint: {'x': 0, 'y': 0}
        ```
    
    Reference: https://kivy.org/doc/stable/api-kivy.uix.widget.html#kivy.uix.widget.Widget.pos_hint
    """
    
    def bind(self, **kwargs: Any) -> None:
        """Bind callbacks to button events and property changes.
        
        Extends Widget.bind() to include button-specific events like on_press
        and on_release, in addition to inherited property bindings.
        
        Args:
            **kwargs: Event/property names mapping to callback functions.
        
        Button-Specific Events:
            on_press: Fired when button is initially pressed/touched.
                      Callback receives (instance,) as argument.
            on_release: Fired when button is released after being pressed.
                        Callback receives (instance,) as argument.
            state: Fired when button state changes between 'normal' and 'down'.
                   Callback receives (instance, new_state) as arguments.
        
        Inherited Property Bindings:
            size, pos, text (from Label), disabled, etc.
        
        Returns:
            None
        
        Usage (on_press):
            >>> def button_pressed(btn):
            ...     print(f'Button {btn.text} was pressed!')
            >>> btn = Button(text='Click me')
            >>> btn.bind(on_press=button_pressed)
        
        Usage (on_release):
            >>> def button_released(btn):
            ...     print(f'Button {btn.text} was released!')
            >>> btn.bind(on_release=button_released)
        
        Usage (state change):
            >>> def state_changed(btn, state):
            ...     print(f'Button state: {state}')  # 'normal' or 'down'
            >>> btn.bind(state=state_changed)
        
        Usage (multiple bindings):
            >>> btn.bind(
            ...     on_press=on_press_callback,
            ...     on_release=on_release_callback,
            ...     size=on_size_changed
            ... )
        
        Reference: https://kivy.org/doc/stable/api-kivy.event.html#kivy.event.EventDispatcher.bind
        """
        ...