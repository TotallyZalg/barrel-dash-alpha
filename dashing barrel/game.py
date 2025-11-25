import pygame, sys, random, os
from pygame.locals import *

# modules
import level
import coin, fireball, person
import powerup
from layout import *
from board import *

level.init()

LEADERBOARD_FILE = "leaderboard.txt"

# ============================ AUDIO SETUP ============================
try:
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    bg_music = pygame.mixer.Sound("bg_music.mp3")
    jump_sound = pygame.mixer.Sound("jump.wav")
    hit_sound = pygame.mixer.Sound("hit.wav")
    bg_music.set_volume(0.2)
    jump_sound.set_volume(0.3)
    hit_sound.set_volume(0.7)
except Exception as e:
    print(f"Audio files not found or failed to load: {e}")
    bg_music = jump_sound = hit_sound = None

if bg_music:
    bg_music.play(-1)

# ============================ LEADERBOARD & PAUSE ============================
def load_leaderboard():
    if not os.path.exists(LEADERBOARD_FILE):
        return []
    with open(LEADERBOARD_FILE, "r") as f:
        lines = [line.strip().split(",") for line in f.readlines() if line.strip()]
    try:
        return sorted([(name, int(score)) for name, score in lines], key=lambda x: x[1], reverse=True)
    except:
        return []

def save_score(name, score):
    lb = load_leaderboard()
    lb.append((name, score))
    lb = sorted(lb, key=lambda x: x[1], reverse=True)[:10]
    with open(LEADERBOARD_FILE, "w") as f:
        for n, s in lb:
            f.write(f"{n},{s}\n")

def show_leaderboard(screen, font):
    lb = load_leaderboard()
    title = font.render("LEADERBOARD", True, (153,87,35))
    screen.blit(title, (150, 80))
    if not lb:
        msg = font.render("No scores yet!", True, (53,40,31))
        screen.blit(msg, (220, 140))
        return
    start_y = 140
    for i, (name, score) in enumerate(lb[:10]):
        color = (255,0,0) if i < 3 else (53,40,31)
        text = font.render(f"{i+1}. {name} - {score}", True, color)
        screen.blit(text, (160, start_y + i * 32))

def draw_pause_menu(screen, font):
    overlay = pygame.Surface((board.screen_width, board.screen_height), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))
    title = font.render("PAUSED", True, board.red)
    screen.blit(title, (board.screen_width//2 - title.get_width()//2, 180))
    options = ["E - Resume", "R - Restart Level", "Q - Quit Game"]
    y = 280
    for txt in options:
        line = font.render(txt, True, board.white)
        screen.blit(line, (board.screen_width//2 - line.get_width()//2, y))
        y += 50

# ============================ MAIN GAME ============================
def main():
    pygame.init()
    clock = pygame.time.Clock()

    start = False
    continue_screen = False
    show_leaderboard_screen = False
    paused = False
    name_entry_screen = False
    post_leaderboard_restart = False

    secret_buffer = ""
    HECK_SECRET = "heckermode"

    game = Game()
    board = game.board
    living_beings = game.living_beings
    player_score = 0
    game_over_score = 0
    player_name = ""

    while True:
        # START / TITLE SCREEN
        if not start and not continue_screen and not show_leaderboard_screen and not name_entry_screen and not post_leaderboard_restart:
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_q):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN and event.key == K_e:
                    start = True
                if event.type == KEYDOWN and event.key == K_l:
                    show_leaderboard_screen = True
                if event.type == KEYDOWN and event.unicode:
                    secret_buffer += event.unicode.lower()
                    if HECK_SECRET in secret_buffer:
                        living_beings.player.heck_active = True
                        secret_buffer = ""

            board.screen.fill(board.cream)
            game.drawStartScreen()
            pygame.display.update()

        # LEADERBOARD (standalone)
        elif show_leaderboard_screen:
            board.screen.fill(board.cream)
            show_leaderboard(board.screen, board.myFont)
            back_text = board.myFont.render("PRESS ENTER TO RETURN", True, board.dark_brown)
            board.screen.blit(back_text, (150, 600))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_q):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN and event.key == K_RETURN:
                    show_leaderboard_screen = False

        # LEVEL COMPLETE SCREEN
        elif continue_screen:
            board.screen.fill(board.cream)
            continue_text = board.myFont.render("LEVEL COMPLETE!", True, board.font_color)
            board.screen.blit(continue_text, (200, 200))
            cont = board.myFont.render("PRESS 'E' TO CONTINUE", True, board.dark_brown)
            board.screen.blit(cont, (180, 260))
            lvl = board.myFont.render(f"Current Level: {level.level}", True, board.font_color)
            board.screen.blit(lvl, (240, 320))
            scr = board.myFont.render(f"Score: {living_beings.player.points}", True, board.red)
            board.screen.blit(scr, (240, 360))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_q):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN and event.key == K_e:
                    continue_screen = False
                    start = True
                    game.emptyTheSprites()
                    game = Game()
                    board = game.board
                    living_beings = game.living_beings
                    living_beings.player.points = player_score

        # NAME ENTRY SCREEN (after game over)
        elif name_entry_screen:
            board.screen.fill(board.cream)
            game.drawGameOverScreen(game_over_score)
            prompt = board.myFont.render("ENTER 3-LETTER NAME:", True, board.font_color)
            board.screen.blit(prompt, (board.startFontx - 60, board.startFonty + 150))
            name_display = board.myFont.render(player_name + ("_" if len(player_name) < 3 else ""), True, board.red)
            board.screen.blit(name_display, (board.startFontx + 80, board.startFonty + 200))
            submit_text = board.myFont.render("PRESS ENTER TO SUBMIT", True, board.dark_brown)
            board.screen.blit(submit_text, (board.startFontx - 20, board.startFonty + 280))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_q):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_RETURN and len(player_name) == 3:
                        save_score(player_name, game_over_score)
                        name_entry_screen = False
                        show_leaderboard_screen = True
                        post_leaderboard_restart = True
                    elif event.key == K_BACKSPACE:
                        player_name = player_name[:-1]
                    elif event.unicode.isalpha() and len(player_name) < 3:
                        player_name += event.unicode.upper()

        # POST-LEADERBOARD RESTART SCREEN
        elif post_leaderboard_restart:
            board.screen.fill(board.cream)
            show_leaderboard(board.screen, board.myFont)
            restart_text = board.myFont.render("PRESS R TO PLAY AGAIN", True, board.dark_brown)
            quit_text = board.myFont.render("PRESS Q TO QUIT", True, board.dark_brown)
            board.screen.blit(restart_text, (180, 580))
            board.screen.blit(quit_text, (230, 620))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_q):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN and event.key == K_r:
                    level.level = 1
                    player_score = 0
                    post_leaderboard_restart = False
                    show_leaderboard_screen = False
                    start = True
                    game.emptyTheSprites()
                    game = Game()
                    board = game.board
                    living_beings = game.living_beings

        # ACTUAL GAMEPLAY
        else:
            if not paused:
                game.makeFire()

                for event in pygame.event.get():
                    if event.type == QUIT:
                        pygame.quit()
                        sys.exit()
                    if event.type == KEYDOWN:
                        if event.key == K_ESCAPE:
                            paused = True
                        elif event.key == K_a:
                            living_beings.player.changespeed(board.left)
                        elif event.key == K_d:
                            living_beings.player.changespeed(board.right)
                        elif event.key == K_w:
                            living_beings.player.changespeed(board.up)
                        elif event.key == K_s:
                            living_beings.player.changespeed(board.down)
                        elif event.key == K_SPACE:
                            if living_beings.player.heck_fly and living_beings.player.is_flying:
                                living_beings.player.movey = -5
                                living_beings.player.flying_space_down = True
                            else:
                                living_beings.player.jump()
                                if jump_sound:
                                    jump_sound.play()
                        elif event.key == K_f:
                            living_beings.player.swing_hammer()
                        elif event.key == K_1 and living_beings.player.heck_active:
                            living_beings.player.heck_fly = not living_beings.player.heck_fly
                            living_beings.player.is_flying = living_beings.player.heck_fly
                        elif event.key == K_2 and living_beings.player.heck_active:
                            living_beings.player.heck_god = not living_beings.player.heck_god
                            living_beings.player.immune = living_beings.player.heck_god
                            if living_beings.player.heck_god:
                                living_beings.player.immune_timer = 99999999
                        elif event.key == K_3 and living_beings.player.heck_active:
                            try:
                                nx = living_beings.player.rect.right + 20
                                ny = living_beings.player.rect.y
                                newcoin = coin.Coin("Coin", nx, ny, board.coin, 20, 20)
                                board.allCoins.add(newcoin)
                            except: pass
                        elif event.key == K_l:
                            show_leaderboard_screen = True

                    elif event.type == KEYUP:
                        if event.key == K_a:
                            living_beings.player.changespeed(board.lefti)
                        elif event.key == K_d:
                            living_beings.player.changespeed(board.righti)
                        elif event.key == K_w:
                            living_beings.player.movey = 0
                        elif event.key == K_s:
                            living_beings.player.movey = 0
                        elif event.key == K_SPACE:
                            if living_beings.player.heck_fly and living_beings.player.is_flying:
                                living_beings.player.flying_space_down = False
                                living_beings.player.movey = 1

                    if event.type == KEYDOWN and event.unicode:
                        secret_buffer += event.unicode.lower()
                        if HECK_SECRET in secret_buffer:
                            living_beings.player.heck_active = True
                            secret_buffer = ""

                if living_beings.player.heck_fly and living_beings.player.is_flying and living_beings.player.flying_space_down:
                    living_beings.player.movey = -5

                living_beings.player.handle_keys()
                living_beings.donkey.handle_keys()
                if living_beings.donkey1:
                    living_beings.donkey1.handle_keys()
                for fireb in list(board.allFireballs):
                    try: fireb.handle_keys()
                    except: pass

                prev_lives = getattr(living_beings.player, "_prev_lives", 3)
                if living_beings.player.lives < prev_lives and hit_sound:
                    hit_sound.play()
                living_beings.player._prev_lives = living_beings.player.lives

                if not living_beings.player.lives:
                    game_over_score = living_beings.player.points
                    player_name = ""
                    name_entry_screen = True
                    game.emptyTheSprites()
                    level.level = 1

                if pygame.sprite.collide_rect(living_beings.player, living_beings.princess):
                    player_score = living_beings.player.points
                    level.level += 1
                    continue_screen = True
                    start = False

            # DRAWING
            if board.background_img:
                board.screen.blit(board.background_img, (0, 0))
            else:
                board.screen.fill(board.cream)

            living_beings.player.draw()
            board.allSprites.draw(board.screen)
            board.allbStairs.draw(board.screen)
            board.allCoins.draw(board.screen)
            board.allPowerUps.draw(board.screen)

            levelno = board.myFont.render(f"Level : {level.level}", True, board.font_color)
            board.screen.blit(levelno, (board.screen_width - 9*board.border_width, board.screen_height - 2*board.border_width))

            if living_beings.player.heck_active:
                hm_text = board.myFont.render("HECKERMODE ACTIVE", True, (180,0,180))
                board.screen.blit(hm_text, (board.screen_width - 14*board.border_width, 20))

            if living_beings.player.heck_god:
                gm = board.myFont.render("GOD", True, (255,105,180))
                board.screen.blit(gm, (board.screen_width - 9*board.border_width, 40))

            if paused:
                draw_pause_menu(board.screen, board.myFont)

            clock.tick(60)
            pygame.display.update()

if __name__ == "__main__":
    main()