from manim import *
import json
import os

BG_COLOR = "#0D1117"
PRIMARY = "#00F0FF"     # Neon Cyan
SECONDARY = "#00FF88"   # Neon Emerald
ACCENT = "#FFD700"      # Gold / Yellow
DANGER = "#FF2E63"      # Bright YouTube Red
MUTED = "#8B949E"       # GitHub Muted Gray

class BrandIntro(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        
        # Outer Glowing Hexagon
        hex_outer = RegularPolygon(n=6, radius=1.2, color=PRIMARY, stroke_width=4)
        hex_inner = RegularPolygon(n=6, radius=0.9, color=SECONDARY, stroke_width=2)
        
        # Center Tech Nodes
        dot_center = Dot(point=ORIGIN, radius=0.12, color=WHITE)
        lines = VGroup()
        for v in hex_inner.get_vertices():
            lines.add(Line(ORIGIN, v, color=PRIMARY, stroke_width=1.5, stroke_opacity=0.6))
            
        logo = VGroup(hex_outer, hex_inner, lines, dot_center).shift(UP*0.5)
        
        # Typography
        brand_name = Text("ALGOVISUAL", font_size=42, color=WHITE, weight=BOLD)
        brand_name.next_to(logo, DOWN, buff=0.45)
        
        # Highlight letters
        brand_tagline = Text("COMPLEX CODE VISUALIZED", font_size=18, color=PRIMARY, weight=SEMIBOLD)
        brand_tagline.next_to(brand_name, DOWN, buff=0.2)
        
        # Animations
        self.play(
            SpinInFromNothing(logo, run_time=1.0),
            FadeIn(brand_name, shift=UP*0.2, run_time=0.8)
        )
        self.play(
            hex_outer.animate.rotate(PI/6).set_color(SECONDARY),
            hex_inner.animate.rotate(-PI/6).set_color(PRIMARY),
            FadeIn(brand_tagline, shift=UP*0.1),
            run_time=0.9
        )
        self.wait(0.5)
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.4)


class BrandOutro(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        
        # Header Call to Action
        title = Text("Master Algorithms in 60 Seconds", font_size=36, color=PRIMARY, weight=BOLD)
        title.to_edge(UP, buff=0.8)
        self.play(Write(title), run_time=0.8)
        
        # Interactive Subscribe Button Container
        sub_card = RoundedRectangle(corner_radius=0.2, height=1.2, width=4.5, color=DANGER, fill_color=DANGER, fill_opacity=1.0)
        sub_text = Text("SUBSCRIBE", font_size=24, color=WHITE, weight=BOLD)
        sub_bell = Text("🔔", font_size=24)
        sub_content = VGroup(sub_bell, sub_text).arrange(RIGHT, buff=0.25).move_to(sub_card.get_center())
        sub_button = VGroup(sub_card, sub_content).move_to(UP*0.2)
        
        self.play(FadeIn(sub_button, scale=0.8), run_time=0.7)
        self.wait(0.6)
        
        # Simulate click & change to Subscribed
        subscribed_card = RoundedRectangle(corner_radius=0.2, height=1.2, width=5.0, color="#21262D", fill_color="#21262D", fill_opacity=1.0)
        subscribed_text = Text("SUBSCRIBED", font_size=22, color=MUTED, weight=BOLD)
        subscribed_check = Text("✓", font_size=24, color=SECONDARY, weight=BOLD)
        subscribed_bell = Text("🔔", font_size=22, color=ACCENT)
        subscribed_content = VGroup(subscribed_check, subscribed_text, subscribed_bell).arrange(RIGHT, buff=0.2).move_to(subscribed_card.get_center())
        subscribed_button = VGroup(subscribed_card, subscribed_content).move_to(UP*0.2)
        
        # Button click pulse
        self.play(
            sub_button.animate.scale(0.95),
            run_time=0.2
        )
        self.play(
            Transform(sub_button, subscribed_button),
            run_time=0.4
        )
        
        # Next Video Callout
        badge = RoundedRectangle(corner_radius=0.15, height=1.0, width=8.5, color=SECONDARY, fill_color="#102518", fill_opacity=0.8)
        badge_t1 = Text("New Daily Visualizations Every Day at 10:00 AM", font_size=20, color=SECONDARY, weight=BOLD)
        badge_t2 = Text("Like & Share to support free computer science education!", font_size=18, color=WHITE)
        badge_content = VGroup(badge_t1, badge_t2).arrange(DOWN, buff=0.15).move_to(badge.get_center())
        badge_grp = VGroup(badge, badge_content).next_to(subscribed_button, DOWN, buff=0.5)
        
        self.play(FadeIn(badge_grp, shift=UP*0.2), run_time=0.8)
        
        # Total duration matches ~5.8s
        self.wait(1.5)
        self.play(FadeOut(Group(*self.mobjects)), run_time=0.4)
