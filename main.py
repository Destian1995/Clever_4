from pathlib import Path

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.screenmanager import NoTransition, ScreenManager

from database import init_db
from screens.assessment_result import AssessmentResultScreen
from screens.difficulty_screen import AssessmentScreen, DifficultyScreen
from screens.iq_screen import IQScreen
from screens.menu_screen import MenuScreen
from screens.result_screen import StatsScreen
from screens.test_screen import TestScreen


class CleverApp(App):
    title = "Clever 4"
    icon = str(Path(__file__).resolve().parent / "assets" / "icon-v2.png")

    def build(self):
        init_db(Path(self.user_data_dir) / "cognition.db")
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self._on_key)
        manager = ScreenManager(transition=NoTransition(), size=Window.size)
        manager.add_widget(MenuScreen(name="menu"))
        manager.add_widget(AssessmentScreen(name="assessment"))
        manager.add_widget(DifficultyScreen(name="difficulty"))
        manager.add_widget(TestScreen(name="test"))
        manager.add_widget(StatsScreen(name="result"))
        manager.add_widget(AssessmentResultScreen(name="review"))
        manager.add_widget(IQScreen(name="iq"))
        return manager

    def _on_key(self, _window, key, *_):
        if key != 27 or not self.root or self.root.current == "menu":
            return False
        if self.root.current == "test":
            self.root.current_screen.confirm_exit()
        elif self.root.current in ("review", "iq"):
            self.root.current_screen.back()
        else:
            self.root.current = "menu"
        return True

    def on_pause(self):
        if self.root.current == "test":
            self.root.current_screen.suspend()
        return True


if __name__ == "__main__":
    CleverApp().run()
