import os
from jinja2 import Environment, FileSystemLoader, select_autoescape

class PromptEngine:
    def __init__(self):
        # Point to the templates directory
        template_dir = os.path.join(os.path.dirname(__file__), "templates")
        
        # Initialize Jinja Environment with caching
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True
        )

    def render(self, template_name: str, **kwargs) -> str:
        """
        Renders a specific template with provided data.
        """
        try:
            template = self.env.get_template(template_name)
            return template.render(**kwargs)
        except Exception as e:
            # Fallback safe prompt in case template fails
            print(f"❌ Template Error: {e}")
            return f"Error rendering prompt. Input: {kwargs.get('user_input', '')}"

# Singleton instance
prompt_engine = PromptEngine()