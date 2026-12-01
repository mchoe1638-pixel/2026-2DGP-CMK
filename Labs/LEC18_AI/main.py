from pico2d import open_canvas, close_canvas
import game_framework

import play_mode as start_mode

open_canvas(1280, 1024)
game_framework.run(start_mode)
close_canvas()
#선택하는데
#두가지 선택지는 모두 and조건이다
#첫번째 시퀸스는 문을열고, 셀렉하고, 문으로 걸어가고, 문을 선택한다
    #첫번째 시퀸스의 셀렉은 문을 열거나, 시퀸스하거나, 문을 부순다
        #첫번째 시퀸스의 셀렉의 시퀸스는 문의 잠금을 해제하거나, 문을 연다

#두번째 시퀸스는 창문으로 가고, 셀렉하고, 창문을 타고, 창문을 닫는다
    #두번째 시퀸스의 셀렉터는 창문을 열거나, 시퀸스하거나, 창문을 부순다
        #두번째 시퀸스의 셀렉터의 시퀸스는 창문을 잠그거나, 창문을 연다
