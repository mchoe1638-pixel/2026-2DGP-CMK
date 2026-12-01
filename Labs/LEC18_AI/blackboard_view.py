import py_trees
from pico2d import load_image, load_font, get_canvas_height

CHALK_COLOR = (240, 240, 225)  # 분필 색
SCREEN_MARGIN = 10  # 화면 가장자리와 칠판 사이 간격
TEXT_LEFT_PADDING = 25  # 칠판 왼쪽 테두리에서 글자까지
TITLE_TOP_PADDING = 35  # 칠판 위쪽 테두리에서 제목까지
LINE_HEIGHT = 26  # 한 줄 높이


class BlackboardView:
    """py_trees 블랙보드의 내용(key: 값)을 화면 왼쪽 위 칠판에 보여 주는 UI 객체"""

    def __init__(self) -> None:
        self.image = load_image('blackboard.png')  # 칠판 그림 (360 x 170)
        self.title_font = load_font('ENCR10B.TTF', 24)
        self.font = load_font('ENCR10B.TTF', 20)
        # 화면 왼쪽 위 구석
        self.x = SCREEN_MARGIN + self.image.w // 2
        self.y = get_canvas_height() - SCREEN_MARGIN - self.image.h // 2

    def update(self) -> None:
        pass  # 그리기만 하는 UI - game_world.update() 가 모든 객체에 호출하므로 비워 둔다.

    def draw(self) -> None:
        self.image.draw(self.x, self.y)
        left = self.x - self.image.w // 2 + TEXT_LEFT_PADDING
        top = self.y + self.image.h // 2 - TITLE_TOP_PADDING
        self.title_font.draw(left, top, 'BLACKBOARD', CHALK_COLOR)
        # Blackboard 의 모든 key : 값 을 한 줄씩
        for i, (key, value) in enumerate(sorted(py_trees.blackboard.Blackboard.storage.items())):
            self.font.draw(left, top - (i + 1.5) * LINE_HEIGHT, f'{key}: {value}', CHALK_COLOR)
