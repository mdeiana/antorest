class Widget:
    def register_event_type(self, event_type: str) -> None:
        """Register a custom event type.
        
        Args:
            event_type: Event name (must start with 'on_').
        """
        ...