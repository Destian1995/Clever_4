
from kivy.uix.screenmanager import ScreenManager, FadeTransition
from kivymd.app import MDApp

from database import init_db, check_and_reset_weekly
from screens.splash_screen import SplashScreen
from screens.menu_screen import MenuScreen
from screens.difficulty_screen import DifficultyScreen
from screens.test_screen import TestScreen
from screens.result_screen import StatsScreen


class CleverApp(MDApp):
    def build(self):
        init_db()
        check_and_reset_weekly()

        # ── Тема: тёмный DeepPurple + Cyan акцент ──────────────────────────
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.accent_palette  = "Cyan"
        self.theme_cls.theme_style     = "Dark"

        sm = ScreenManager(transition=FadeTransition(duration=0.25))
        sm.add_widget(SplashScreen(name='splash'))
        sm.add_widget(MenuScreen(name='menu'))
        sm.add_widget(DifficultyScreen(name='difficulty'))
        sm.add_widget(TestScreen(name='test'))
        sm.add_widget(StatsScreen(name='result'))
        return sm


if __name__ == '__main__':
    CleverApp().run()
