import random
import math

from pico2d import load_image, load_font, draw_rectangle, get_canvas_width, get_canvas_height
import py_trees
from py_trees.common import Access, Status
import game_framework
import game_world
import common  # play_mode 가 만든 소년을 common.boy 로 사용한다.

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

ANIMATION_NAMES = ['Walk', 'Idle']

ARRIVE_DISTANCE_PX = 10.0  # 목표까지 이 거리(10px) 안에 들어오면 도착한 것으로 본다.
CHASE_DISTANCE_PX = 7.0 * PIXEL_PER_METER  # 7m, 약 233 픽셀 - 소년이 이 안에 있으면 추적
WANDER_MARGIN_PX = 100  # 배회 목적지는 화면 가장자리에서 100px 안쪽에서 고른다.


# ======================= 행동 트리 Leaf 노드 =======================
# Leaf 노드는 Behaviour 를 상속하고, update() 에서 일을 한 뒤 상태값을 return 한다.
#   Action    : 끝났으면 SUCCESS, 진행 중이면 RUNNING, 실패하면 FAILURE
#   Condition : 조건을 검사해서 SUCCESS 또는 FAILURE 만 (RUNNING 없음)

class SetTargetLocation(py_trees.behaviour.Behaviour):
    """[2단계] Action - 블랙보드의 target 을 읽어서 좀비의 목표 위치(tx, ty)로 정한다."""

    def __init__(self, name: str, zombie: 'Zombie') -> None:
        super().__init__(name)
        self.zombie = zombie  # 이 노드가 조종할 좀비
        self.blackboard = self.attach_blackboard_client(name=name)
        self.blackboard.register_key(key='target', access=Access.READ)  # target 은 읽기만

    def update(self) -> Status:
        self.zombie.tx, self.zombie.ty = self.blackboard.target  # Blackboard -> 좀비의 목표 위치
        return Status.SUCCESS  # 한 번에 끝 -> 바로 SUCCESS


class MoveTo(py_trees.behaviour.Behaviour):
    """[3단계] Action - 좀비를 목표 위치(tx, ty) 쪽으로 이번 프레임만큼 움직인다."""

    def __init__(self, name: str, zombie: 'Zombie', arrive_distance: float = ARRIVE_DISTANCE_PX) -> None:
        super().__init__(name)
        self.zombie = zombie
        self.arrive_distance = arrive_distance  # 이 거리 안에 들어오면 도착

    def update(self) -> Status:
        z = self.zombie
        dx, dy = z.tx - z.x, z.ty - z.y  # 목표까지 남은 거리
        distance = math.hypot(dx, dy)
        if distance < self.arrive_distance:
            z.state = 'Idle'
            return Status.SUCCESS  # 도착 -> SUCCESS (Idle)

        z.state = 'Walk'  # 아직 가는 중 -> Walk
        z.dir = math.atan2(dy, dx)  # 목표 방향 (radian)
        # step : 이번 프레임에 갈 거리. 남은 거리를 넘지 않게 -> 목표를 지나치지 않음
        step = min(distance, RUN_SPEED_PPS * game_framework.frame_time)
        z.x += step * math.cos(z.dir)
        z.y += step * math.sin(z.dir)
        return Status.RUNNING  # 이번 프레임만큼 이동 -> RUNNING, 다음 tick 에 이어서


class SetRandomLocation(py_trees.behaviour.Behaviour):
    """[5단계] Action - 화면 안의 임의의 위치를 골라 목적지로 정한다."""

    def __init__(self, name: str, zombie: 'Zombie') -> None:
        super().__init__(name)
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=name)
        self.blackboard.register_key(key='target', access=Access.WRITE)  # 새 목적지를 쓰므로 WRITE

    def update(self) -> Status:
        # 화면 가장자리에서 100px 안쪽의 임의의 위치
        x = random.randint(WANDER_MARGIN_PX, get_canvas_width() - WANDER_MARGIN_PX)
        y = random.randint(WANDER_MARGIN_PX, get_canvas_height() - WANDER_MARGIN_PX)
        self.blackboard.target = (x, y)  # Blackboard 에 기록 -> 칠판과 손가락 마커에 표시
        self.zombie.tx, self.zombie.ty = x, y  # 좀비의 목표 위치로도 설정
        return Status.SUCCESS


class IsBoyNearby(py_trees.behaviour.Behaviour):
    """[6단계] Condition - 소년이 근처(distance 안)에 있는가?"""

    def __init__(self, name: str, zombie: 'Zombie', distance: float = CHASE_DISTANCE_PX) -> None:
        super().__init__(name)
        self.zombie = zombie
        self.distance = distance

    def update(self) -> Status:
        boy = common.boy  # common.boy 로 소년의 위치를 안다
        if math.hypot(boy.x - self.zombie.x, boy.y - self.zombie.y) < self.distance:
            return Status.SUCCESS
        return Status.FAILURE  # Condition 은 SUCCESS 또는 FAILURE 만


class MoveToBoy(MoveTo):
    """[6단계] Action - 소년한테 가기. MoveTo 를 상속해서 이동 코드를 그대로 재사용한다."""

    def __init__(self, name: str, zombie: 'Zombie') -> None:
        super().__init__(name, zombie)
        self.blackboard = self.attach_blackboard_client(name=name)
        self.blackboard.register_key(key='target', access=Access.WRITE)

    def update(self) -> Status:
        # 매 tick 소년의 현재 위치를 목표로 -> 칠판·손가락 마커에도 표시
        boy = common.boy
        self.zombie.tx, self.zombie.ty = boy.x, boy.y
        self.blackboard.target = (int(boy.x), int(boy.y))
        return super().update()  # MoveTo 의 이동 : RUNNING, 닿으면 SUCCESS

    def terminate(self, new_status: Status) -> None:
        # 노드가 끝나거나 중간에 멈춰질 때 호출된다.
        # 소년이 멀어져 멈춰지면(INVALID) 제자리에 선다.
        if new_status == Status.INVALID:
            self.zombie.state = 'Idle'


class SetPatrolLocation(py_trees.behaviour.Behaviour):
    """[8단계, 10단계에서 수정] Action - 이번에 갈 순찰 지점을 목적지로 정한다."""

    def __init__(self, name: str, zombie: 'Zombie') -> None:
        super().__init__(name)
        self.zombie = zombie
        self.blackboard = self.attach_blackboard_client(name=name)
        self.blackboard.register_key(key='target', access=Access.WRITE)

    def update(self) -> Status:
        z = self.zombie
        # 8단계는 지점을 고르자마자 번호를 넘겼다 -> 추적으로 순찰이 끊기면 가던 지점을 건너뜀.
        # 10단계 : loc_no = 지금 가고 있는 지점의 번호.
        #          그 지점에 실제로 도착했을 때만 다음 번호로 넘긴다. (끝이면 0번으로)
        #          -> 끊겼다 다시 시작해도 가던 지점으로 간다.
        px, py = z.patrol_locations[z.loc_no]
        if math.hypot(px - z.x, py - z.y) < ARRIVE_DISTANCE_PX:
            z.loc_no = (z.loc_no + 1) % len(z.patrol_locations)
        x, y = z.patrol_locations[z.loc_no]
        self.blackboard.target = (x, y)  # Blackboard 와 좀비의 목표 위치에 설정
        z.tx, z.ty = x, y
        return Status.SUCCESS


# ======================= 좀비 =======================

class Zombie:
    images = None
    font = None
    marker_image = None

    def load_images(self):
        if Zombie.images is None:
            Zombie.images = {
                name: [load_image(f'./zombie/{name} ({i}).png') for i in range(1, 11)]
                for name in ANIMATION_NAMES
            }
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')

    def __init__(self, x=None, y=None):
        self.load_images()
        self.x = x if x is not None else random.randint(100, get_canvas_width() - 100)
        self.y = y if y is not None else random.randint(100, get_canvas_height() - 100)
        self.dir = 0.0  # 이동 방향 (라디안)
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0  # 주운 공의 개수

        self.tx, self.ty = None, None  # 좀비의 목표 위치 : 처음에는 없음 (행동 트리 노드가 정한다)

        # 순찰 지점 : 앞으로 갔다가 같은 길로 되돌아오도록 나열 (8단계)
        self.patrol_locations = [(43, 274), (1118, 274), (1050, 494), (575, 804), (235, 991),
                                 (575, 804), (1050, 494), (1118, 274)]
        self.loc_no = 0  # 지금 가고 있는 순찰 지점의 번호

        # py_trees 블랙보드: 행동 트리 노드들이 함께 읽고 쓰는 데이터 저장소
        self.blackboard = py_trees.blackboard.Client(name='Zombie')
        self.blackboard.register_key(key='target', access=Access.WRITE)
        self.blackboard.target = (1000, 1000)  # 목표 위치
        print(py_trees.display.unicode_blackboard())  # 확인용: 블랙보드 내용을 콘솔에 출력

        # 행동 트리 만들기 - 아래 한 줄만 바꾸면 단계별 트리를 실행해 볼 수 있다.
        #   self.build_behavior_tree()         # 4단계 : Set Target Location -> Move To
        #   self.build_wander_tree()           # 5단계 : 배회
        #   self.build_chase_tree()            # 6단계 : 소년 추적
        #   self.build_chase_or_wander_tree()  # 7단계 : 배회하다가 소년 발견하면 추적
        #   self.build_patrol_tree()           # 8단계 : 순찰
        self.build_chase_or_patrol_tree()      # 9·10단계 : 순찰하다가 소년 발견하면 추적

    # ---------------- 행동 트리 구성 ----------------
    # 노드 객체 하나는 부모를 하나만 가질 수 있으므로, 서브트리는 쓸 때마다 새로 만든다.

    def make_chase_sequence(self) -> py_trees.composites.Sequence:
        # 조건 노드가 SUCCESS 일 때만 Move To Boy 가 실행된다.
        # memory=False : 매 tick 조건부터 다시 검사 -> 소년이 멀어지면 바로 추적 중단
        return py_trees.composites.Sequence('Chase', memory=False, children=[
            IsBoyNearby('Is Boy Nearby', self),
            MoveToBoy('Move To Boy', self),
        ])

    def make_wander_sequence(self) -> py_trees.composites.Sequence:
        # memory=True : 이동이 끝난 뒤에 새 위치를 고름. False 이면 매 tick 마다 위치가 바뀜
        # 도착해서 SUCCESS -> 다음 tick 에 처음부터 다시 -> 새 위치를 골라 또 이동 (계속 배회)
        return py_trees.composites.Sequence('Wander', memory=True, children=[
            SetRandomLocation('Set Random Location', self),
            MoveTo('Move To', self),
        ])

    def make_patrol_sequence(self) -> py_trees.composites.Sequence:
        # Wander 와 같은 구조 - 목적지를 고르는 노드만 바뀜
        # memory=True : 도착할 때까지 Move To 를 이어서 실행
        return py_trees.composites.Sequence('Patrol', memory=True, children=[
            SetPatrolLocation('Set Patrol Location', self),
            MoveTo('Move To', self),
        ])

    def set_behavior_tree(self, root: py_trees.behaviour.Behaviour) -> None:
        self.bt = py_trees.trees.BehaviourTree(root)  # root 노드를 지정해서 BT 생성
        self.bt_snapshot = ''  # 콘솔에 마지막으로 출력한 트리 상태

    def build_behavior_tree(self) -> None:
        """[4단계] Sequence 'Wander' = Set Target Location -> Move To"""
        # memory=True : Move To 가 RUNNING 이면 다음 tick 에 이어서 실행
        self.set_behavior_tree(py_trees.composites.Sequence('Wander', memory=True, children=[
            SetTargetLocation('Set Target Location', self),
            MoveTo('Move To', self),
        ]))

    def build_wander_tree(self) -> None:
        """[5단계] 배회 : Set Random Location -> Move To"""
        self.set_behavior_tree(self.make_wander_sequence())

    def build_chase_tree(self) -> None:
        """[6단계] 소년 추적 : Is Boy Nearby -> Move To Boy"""
        self.set_behavior_tree(self.make_chase_sequence())

    def build_chase_or_wander_tree(self) -> None:
        """[7단계] Selector : 추적 또는 배회"""
        # Selector : 자식을 왼쪽부터 시도해서, 처음으로 SUCCESS 나 RUNNING 을 돌려준 자식에서 멈춤
        #            -> 왼쪽의 Chase 가 우선순위가 높고, Wander 는 Chase 가 FAILURE 일 때만 실행
        # memory=False : 배회 중에도 매 tick Chase 부터 다시 시도 -> 소년을 발견하면 즉시 추적으로 전환
        self.set_behavior_tree(py_trees.composites.Selector('Chase or Wander', memory=False, children=[
            self.make_chase_sequence(),
            self.make_wander_sequence(),
        ]))

    def build_patrol_tree(self) -> None:
        """[8단계] 순찰 : Set Patrol Location -> Move To"""
        self.set_behavior_tree(self.make_patrol_sequence())

    def build_chase_or_patrol_tree(self) -> None:
        """[9단계] Selector : 추적 또는 순찰 (7단계의 Wander 자리에 Patrol)"""
        # 평소에는 순찰, 소년이 7m 안에 오면 추적, 멀어지면 다시 순찰
        # (추적 뒤 가던 순찰 지점을 건너뛰던 문제는 10단계 SetPatrolLocation 에서 고침)
        self.set_behavior_tree(py_trees.composites.Selector('Chase or Patrol', memory=False, children=[
            self.make_chase_sequence(),
            self.make_patrol_sequence(),
        ]))

    # ---------------- 게임 객체 ----------------

    def update(self):
        dt = game_framework.frame_time
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * dt) % FRAMES_PER_ACTION
        self.bt.tick()  # root 부터 트리를 한 번 실행 (매 프레임)
        # 디버깅 - 트리 상태를 콘솔에 출력. 매 프레임 출력하면 너무 많으므로 바뀔 때만 출력.
        snapshot = py_trees.display.unicode_tree(self.bt.root, show_status=True)
        if snapshot != self.bt_snapshot:
            print(snapshot)
            self.bt_snapshot = snapshot

    def draw(self):
        image = Zombie.images[self.state][int(self.frame)]
        if math.cos(self.dir) < 0:  # 왼쪽을 향하고 있으면 좌우 반전
            image.composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            image.draw(self.x, self.y, 100, 100)
        Zombie.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        tx, ty = self.blackboard.target
        Zombie.marker_image.draw(tx + 25, ty - 25)  # 블랙보드에 적힌 목표 위치 표시 (손가락 끝이 목적지)
        draw_rectangle(*self.get_bb())

    # 바운딩 박스: (left, bottom, right, top)
    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1
