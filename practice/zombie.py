import random

from pico2d import load_image, draw_rectangle, clamp

import game_framework
import game_world

# 좀비 달리기 속력: km/h -> 픽셀/초
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)

# 좀비 애니메이션 속도: 0.5초에 10프레임
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10

MIN_X, MAX_X = 800, 1600  # 좀비가 오가는 구간


class Zombie:
    images = None

    def load_images(self):
        if Zombie.images is None:
            Zombie.images = {
                'Walk': [load_image(f'./zombie/Walk ({i}).png') for i in range(1, 11)]
            }

    def __init__(self):
        self.load_images()
        self.x, self.y = random.randint(MIN_X, MAX_X), 150
        self.frame = random.randint(0, 9)
        self.dir = random.choice([-1, 1])

    def update(self):
        dt = game_framework.frame_time
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * dt) % FRAMES_PER_ACTION
        self.x += self.dir * RUN_SPEED_PPS * dt
        if self.x > MAX_X:
            self.dir = -1
        elif self.x < MIN_X:
            self.dir = 1
        self.x = clamp(MIN_X, self.x, MAX_X)

    def draw(self):
        image = Zombie.images['Walk'][int(self.frame)]
        if self.dir < 0:
            image.composite_draw(0, 'h', self.x, self.y, 200, 200)
        else:
            image.draw(self.x, self.y, 200, 200)
        draw_rectangle(*self.get_bb())

    def get_bb(self):
        return self.x - 100, self.y - 100, self.x + 100, self.y + 100


#1. zombie.py: 충돌 박스 + 충돌 처리

# import game_world

# class Zombie:
#     # 기존 코드 생략

#     def get_bb(self):
#         return self.x - 50, self.y - 50, self.x + 50, self.y + 50

#     def draw(self):
#         # 기존 그리기 코드
#         draw_rectangle(*self.get_bb())

#     def handle_collision(self, group, other):
#         if group == 'zombie:ball':
#             game_world.remove_object(self)

# get_bb의 50은 예시 값이야. draw_rectangle로 박스를 띄워 보고 좀비 그림에 맞게 숫자를 조절해. 좀비 그림 크기를 줄여서 그리고 있으면 박스도 그 크기에 맞춰야 해.

# # 2. play_mode.py: 그룹 등록 (init() 안, 좀비랑 공을 만든 뒤)
# # python
#     zombies = [Zombie() for _ in range(4)]
#     game_world.add_objects(zombies, 1)

#     for zombie in zombies:
#         game_world.add_collision_pair('zombie:ball', zombie, None)
#     for ball in balls:
#         game_world.add_collision_pair('zombie:ball', None, ball)
# 3. boy.py: 새로 던진 공도 등록 (fire_ball() 안)
# python
#         game_world.add_collision_pair('grass:ball', None, ball)
#         game_world.add_collision_pair('boy:ball', None, ball)
#         game_world.add_collision_pair('zombie:ball', None, ball)

# 이걸 빼먹으면 처음 깔려 있던 공에만 반응하고 던진 공은 좀비를 통과해. 제일 많이 하는 실수야.

# 4. ball.py: 맞힌 공도 사라지게 (선택)
# python
#     def handle_collision(self, group, other):
#         if group == 'boy:ball':
#             game_world.remove_object(self)
#         elif group == 'grass:ball':
#             self.stopped = True
#         elif group == 'zombie:ball':
#             game_world.remove_object(self)

# 공이 좀비를 뚫고 지나가게 하고 싶으면 zombie:ball 분기는 빼면 돼.

# 5. game_world.py: handle_collisions 보강 (중요)

# 강의 코드 그대로 두면 공 두 개가 같은 프레임에 같은 좀비를 맞혔을 때 터져.

# 첫 번째 공과 충돌 → 좀비 remove_object
# 같은 for문이 계속 돌면서 두 번째 공과도 충돌 판정 → 이미 없는 좀비를 또 remove_object → ValueError: Cannot delete non existing object

# 게다가 for문을 도는 도중에 리스트에서 원소를 빼니까 다음 원소를 건너뛰는 문제도 생겨. 아래처럼 바꿔.

# python
# def handle_collisions():
#     for group, pairs in collision_pairs.items():
#         for a in pairs[0][:]:
#             for b in pairs[1][:]:
#                 if a in pairs[0] and b in pairs[1] and collide(a, b):
#                     a.handle_collision(group, b)
#                     b.handle_collision(group, a)
# [:] → 복사본을 돌기 때문에 원본에서 빼도 루프가 꼬이지 않아
# a in pairs[0] and b in pairs[1] → 이번 프레임에 이미 삭제된 객체는 건너뛰어
# 기획상 짚을 점

# 지금 로직대로면 바닥에 굴러다니는 공을 좀비가 밟기만 해도 사라져. "축구공에 맞으면"이 의도라면, 던져서 날아가는 공에만 반응해야 자연스러워. 그럴 땐 좀비 쪽에 조건을 하나 더 걸어.

# python
#     def handle_collision(self, group, other):
#         if group == 'zombie:ball':
#             if not other.stopped:
#                 game_world.remove_object(self)
