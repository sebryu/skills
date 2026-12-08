from explainer_base import *


class Explainer(ExplainerScene):
    def construct(self):
        self.segment("s1")
        title = label("Title", 40).to_edge(UP)
        self.play(Write(title), run_time=1.2)
        self.finish_segment()

        self.segment("s2")
        self.play(title.animate.scale(0.6).to_edge(UP, buff=0.2), run_time=0.8)
        self.finish_segment()

        self.segment("s3")
        self.finish_segment()

        self.segment("s4")
        self.finish_segment()
        self.wait(0.5)
