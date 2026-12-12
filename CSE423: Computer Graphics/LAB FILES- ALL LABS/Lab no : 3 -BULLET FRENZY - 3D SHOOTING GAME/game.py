"""
BULLET FRENZY - 3D SHOOTING GAME
================================

প্রজেক্ট পরিচিতি:
এটি Python, PyOpenGL এবং GLUT ব্যবহার করে তৈরি একটি simple 3D shooting game।
Player arena-র মধ্যে চলাফেরা করে, gun ঘুরিয়ে enemy-দের দিকে গুলি ছোড়ে।
Enemy player-এর দিকে এগিয়ে আসে। গুলি enemy-কে আঘাত করলে score বাড়ে।
Player-এর life শেষ হলে অথবা 10টি bullet miss হলে game over হয়।

প্রধান Game Mechanics:
1. Player Movement: W = সামনে, S = পেছনে।
2. Gun Rotation: A = বামে, D = ডানে।
3. Shooting: Mouse Left Click।
4. Camera: Mouse Right Click দিয়ে first-person/third-person toggle।
5. Camera Adjustment: Arrow keys দিয়ে camera angle ও height পরিবর্তন।
6. Cheat Mode: C দিয়ে toggle; V দিয়ে cheat vision toggle।
7. Restart: R চাপলে game reset হয়।

প্রয়োজনীয় ধারণা:
- PyOpenGL: Python থেকে OpenGL graphics API ব্যবহার করার library।
- GLUT: window, keyboard/mouse input এবং event loop পরিচালনার toolkit।
- 3D Coordinates: এখানে X ও Y arena-র সমতল নির্দেশ করে এবং Z উচ্চতা নির্দেশ করে।
- Rendering: 3D scene-এর object screen-এ আঁকার প্রক্রিয়া।
- Animation: সময়ের সঙ্গে object-এর position/scale পরিবর্তন।
- Collision Detection: bullet enemy-কে স্পর্শ করেছে কি না গণনা।
- Game State: life, score, player position, bullets ও enemies-এর বর্তমান অবস্থা।

Run করার আগে প্রয়োজনীয় package:
    pip install PyOpenGL PyOpenGL_accelerate

চালানোর command:
    python game.py

নোট:
এই ব্যাখ্যাগুলো source code-এর বর্তমান implementation অনুযায়ী লেখা হয়েছে।
"""



from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time

# ---------------- constants ----------------
GRID_LENGTH = 600      # arena goes from -600 to +600 in x and y
TILE = 100             # size of one checkerboard square
WALL_H = 80            # height of the boundary walls
fovY = 120

ENEMY_SPEED = 50       # pixels per second
ENEMY_R = 35           # enemy radius before scaling
ENEMY_Z = 50           # height of the enemy's centre
BULLET_SPEED = 500     # pixels per second
GUN_Z = 65             # height of the gun / bullets
CHEAT_TURN = 90        # degrees per second in cheat mode

# ---------------- game state ----------------
player_pos = [0, 0]
player_angle = -90     # direction the gun faces (degrees, 0 = +x axis)
player_life = 5
game_score = 0
bullets_missed = 0
game_over = False

cheat_mode = False
cheat_vision = False
fp_locked_angle = -90  # first-person camera direction while cheat mode (vision off)

bullets = []           # each bullet: [x, y, z, angle]
# each enemy: [x, y, phase, alive, shot]
# alive = False means "needs a new random spot"; shot = True while cheat mode already fired at it this pass
enemies = []
for i in range(5):
    enemies.append([0, 0, random.uniform(0, 6.28), False, False])
pulse_time = 0

# camera
cam_angle = 90         # position around the arena (degrees)
cam_height = 500
cam_radius = 500
first_person = False

last_time = time.perf_counter()
quad = None            # quadric used for spheres and cylinders


def draw_text(x, y, text, font=GLUT_BITMAP_HELVETICA_18):
    """বাংলা ব্যাখ্যা:
স্ক্রিনে Player Life, Score, Missed Bullet এবং Game Over-এর মতো তথ্য লেখার জন্য এই ফাংশন ব্যবহার করা হয়েছে। প্রথমে projection matrix-এ 2D orthographic coordinate system সেট করা হয়, যাতে লেখার অবস্থান window-এর pixel coordinate অনুযায়ী নির্ধারণ করা যায়। glRasterPos2f() লেখার শুরুর অবস্থান ঠিক করে এবং glutBitmapCharacter() প্রতিটি character আঁকে। শেষে Push/Pop করা matrix restore করা হয়, যাতে 2D text drawing-এর পরিবর্তন 3D scene-এর projection-এ প্রভাব না ফেলে।

Theory:
- Orthographic Projection: দূরত্বের কারণে বস্তুর আকার ছোট-বড় হয় না; UI text আঁকার জন্য সুবিধাজনক।
- Projection/Model-View Matrix: OpenGL-এ projection দৃশ্যের projection নির্ধারণ করে, আর model-view object-এর অবস্থান ও camera transformation নিয়ন্ত্রণ করে।
- Raster Position: Bitmap text কোথা থেকে আঁকা শুরু হবে তা নির্ধারণ করে।"""
    glColor3f(1, 1, 1)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()

    # Set up an orthographic projection that matches window coordinates
    gluOrtho2D(0, 1000, 0, 800)  # left, right, bottom, top

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Draw text at (x, y) in screen coordinates
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(font, ord(ch))

    # Restore original projection and modelview matrices
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)


def draw_shapes():
   
    """বাংলা ব্যাখ্যা:
এই ফাংশন পুরো game scene-এর 3D object আঁকে। প্রথমে nested loop দিয়ে checkerboard floor তৈরি করা হয়। (i + j) % 2 শর্তের মাধ্যমে পাশাপাশি tile-এ দুই রঙ পালাক্রমে বসে। এরপর চারটি boundary wall আঁকা হয়। enemies list-এর প্রতিটি জীবিত enemy-কে sphere দিয়ে আঁকা হয় এবং sine function ব্যবহার করে তার আকার pulse-এর মতো বড়-ছোট করা হয়। Player-এর জন্য cylinder, cube ও sphere দিয়ে পা, শরীর, মাথা, হাত এবং gun তৈরি করা হয়েছে। সবশেষে bullets list-এর প্রতিটি bullet-কে ছোট cube হিসেবে render করা হয়।

Theory:
- Immediate Mode: glBegin()/glEnd() এবং glVertex3f() দিয়ে সরাসরি vertex পাঠিয়ে geometry আঁকা হয়েছে।
- Transformation: glTranslatef() অবস্থান, glRotatef() ঘূর্ণন এবং glScalef() আকার পরিবর্তন করে।
- Matrix Stack: glPushMatrix()/glPopMatrix() transformation আলাদা object-এর মধ্যে সীমাবদ্ধ রাখে।
- Primitive: QUADS, cube, sphere ও cylinder হলো মৌলিক geometric shape।
- Sine Wave Animation: sin()-এর পর্যায়ক্রমিক মান দিয়ে enemy-র pulsing animation তৈরি করা হয়েছে।"""
    n = (2 * GRID_LENGTH) // TILE
    glBegin(GL_QUADS)
    for i in range(n):
        for j in range(n):
            if (i + j) % 2 == 0:
                glColor3f(1, 1, 1)
            else:
                glColor3f(0.7, 0.5, 0.95)
            x1 = -GRID_LENGTH + i * TILE
            y1 = -GRID_LENGTH + j * TILE
            x2 = x1 + TILE
            y2 = y1 + TILE
            glVertex3f(x1, y1, 0)
            glVertex3f(x2, y1, 0)
            glVertex3f(x2, y2, 0)
            glVertex3f(x1, y2, 0)

    # ---------- four boundary walls ----------
    G = GRID_LENGTH
    H = WALL_H
    glColor3f(0, 1, 1)      # cyan: y = +G and y = -G
    glVertex3f(-G, G, 0)
    glVertex3f(G, G, 0)
    glVertex3f(G, G, H)
    glVertex3f(-G, G, H)

    glVertex3f(-G, -G, 0)
    glVertex3f(G, -G, 0)
    glVertex3f(G, -G, H)
    glVertex3f(-G, -G, H)

    glColor3f(0, 1, 0)      # green: x = -G
    glVertex3f(-G, -G, 0)
    glVertex3f(-G, G, 0)
    glVertex3f(-G, G, H)
    glVertex3f(-G, -G, H)

    glColor3f(0, 0, 1)      # blue: x = +G
    glVertex3f(G, -G, 0)
    glVertex3f(G, G, 0)
    glVertex3f(G, G, H)
    glVertex3f(G, -G, H)
    glEnd()

    # ---------- enemies: big red sphere + small black sphere on top ----------
    for e in enemies:
        if not e[3]:
            continue
        s = 1 + 0.3 * math.sin(pulse_time * 3 + e[2])   # shrink and expand
        glPushMatrix()
        glTranslatef(e[0], e[1], ENEMY_Z)
        glScalef(s, s, s)
        glColor3f(1, 0, 0)
        gluSphere(quad, ENEMY_R, 12, 12)
        glTranslatef(0, 0, 32)
        glColor3f(0, 0, 0)
        gluSphere(quad, 15, 10, 10)
        glPopMatrix()

    # ---------- player ----------
    glPushMatrix()
    if game_over:
        # lie down on the side
        glTranslatef(player_pos[0], player_pos[1], 30)
        glRotatef(player_angle, 0, 0, 1)
        glRotatef(-90, 1, 0, 0)
    else:
        glTranslatef(player_pos[0], player_pos[1], 0)
        glRotatef(player_angle, 0, 0, 1)

    # legs (blue cylinders, wide at the hip, thin at the foot)
    glColor3f(0, 0, 1)
    for side in (-1, 1):
        glPushMatrix()
        glTranslatef(0, side * 10, 40)
        glRotatef(180, 1, 0, 0)          # make the cylinder point down
        gluCylinder(quad, 9, 4, 40, 10, 10)
        glPopMatrix()

    # body (olive cuboid 20 x 40 x 40)
    glPushMatrix()
    glColor3f(0.33, 0.4, 0.2)
    glTranslatef(0, 0, 60)
    glScalef(1, 2, 2)
    glutSolidCube(20)
    glPopMatrix()

    # head (black sphere)
    glPushMatrix()
    glColor3f(0, 0, 0)
    glTranslatef(0, 0, 95)
    gluSphere(quad, 14, 10, 10)
    glPopMatrix()

    # arms (skin coloured cylinders pointing forward)
    glColor3f(1, 0.8, 0.6)
    for side in (-1, 1):
        glPushMatrix()
        glTranslatef(8, side * 24, GUN_Z)
        glRotatef(90, 0, 1, 0)           # z axis -> x axis (forward)
        gluCylinder(quad, 5, 5, 36, 10, 10)
        glPopMatrix()

    # gun (gray cylinder, tapered)
    glPushMatrix()
    glColor3f(0.7, 0.7, 0.7)
    glTranslatef(10, 0, GUN_Z)
    glRotatef(90, 0, 1, 0)
    gluCylinder(quad, 8, 2, 55, 10, 10)
    glPopMatrix()

    glPopMatrix()

    # ---------- bullets (small cubes) ----------
    for b in bullets:
        glPushMatrix()
        glTranslatef(b[0], b[1], b[2])
        glColor3f(1, 1, 0)
        glutSolidCube(10)
        glPopMatrix()


def keyboardListener(key, x, y):
    """Handles keyboard inputs for player movement, gun rotation, camera updates, and cheat mode toggles.

বাংলা ব্যাখ্যা:
এই callback function keyboard input গ্রহণ করে। W চাপলে player সামনে এবং S চাপলে পেছনে যায়। player_angle-কে radians-এ রূপান্তর করে cos() ও sin() দিয়ে X ও Y coordinate-এর পরিবর্তন বের করা হয়। A/D দিয়ে gun ঘোরানো হয় (cheat mode চালু থাকলে manual rotation বন্ধ থাকে)। C cheat mode এবং V cheat vision চালু/বন্ধ করে। R চাপলে player position, angle, life, score, missed bullet, cheat state ও bullet list reset করে নতুন game শুরু করা যায়।

Theory:
- Event-driven Programming: ব্যবহারকারী key চাপলে GLUT এই callback চালায়।
- 2D Direction Vector: angle θ হলে X direction = cos(θ), Y direction = sin(θ)।
- Degree to Radian: Python-এর math.sin()/cos() radians নেয়, তাই math.radians() ব্যবহার করা হয়।
- State Management: game-এর বর্তমান অবস্থা global variable-এ রাখা হয়েছে।
- Boundary Checking: abs(nx), abs(ny) দিয়ে player arena-র বাইরে চলে যাচ্ছে কি না পরীক্ষা করা হয়।"""
    global player_angle, cheat_mode, cheat_vision, fp_locked_angle
    global player_life, game_score, bullets_missed, game_over, pulse_time
    key = key.lower()

    # Move forward (W key) - still allowed in cheat mode
    if key == b'w' and not game_over:
        r = math.radians(player_angle)
        nx = player_pos[0] + 12 * math.cos(r)
        ny = player_pos[1] + 12 * math.sin(r)
        if abs(nx) < GRID_LENGTH - 40 and abs(ny) < GRID_LENGTH - 40:
            player_pos[0] = nx
            player_pos[1] = ny

    # Move backward (S key)
    if key == b's' and not game_over:
        r = math.radians(player_angle)
        nx = player_pos[0] - 12 * math.cos(r)
        ny = player_pos[1] - 12 * math.sin(r)
        if abs(nx) < GRID_LENGTH - 40 and abs(ny) < GRID_LENGTH - 40:
            player_pos[0] = nx
            player_pos[1] = ny

    # Rotate gun left (A key) - cheat mode rotates it automatically
    if key == b'a' and not game_over and not cheat_mode:
        player_angle += 5

    # Rotate gun right (D key)
    if key == b'd' and not game_over and not cheat_mode:
        player_angle -= 5

    # Toggle cheat mode (C key)
    if key == b'c' and not game_over:
        cheat_mode = not cheat_mode
        fp_locked_angle = player_angle
        if not cheat_mode:
            cheat_vision = False

    # Toggle cheat vision (V key) - only while cheat mode is on
    if key == b'v' and cheat_mode:
        cheat_vision = not cheat_vision
        if not cheat_vision:
            fp_locked_angle = player_angle

    # Reset the game if R key is pressed
    if key == b'r':
        player_pos[0] = 0
        player_pos[1] = 0
        player_angle = -90
        fp_locked_angle = -90
        player_life = 5
        game_score = 0
        bullets_missed = 0
        game_over = False
        cheat_mode = False
        cheat_vision = False
        pulse_time = 0
        bullets.clear()
        for e in enemies:
            e[3] = False        # idle() will give each one a new random spot


def specialKeyListener(key, x, y):
    """Handles special key inputs (arrow keys) for adjusting the camera angle and height.

বাংলা ব্যাখ্যা:
Arrow key দিয়ে camera নিয়ন্ত্রণ করা হয়। UP/DOWN চাপলে camera height বাড়ে বা কমে; height-এর সর্বোচ্চ ও সর্বনিম্ন সীমা রাখা হয়েছে। LEFT/RIGHT চাপলে cam_angle পরিবর্তিত হয়, ফলে camera arena-র চারপাশে ঘোরে।

Theory:
- Special Key Callback: GLUT arrow key-এর মতো special key-এর জন্য আলাদা callback দেয়।
- Camera Orbit: camera angle পরিবর্তন করে নির্দিষ্ট কেন্দ্রকে ঘিরে camera position বদলানো হয়।
- Clamping: camera height-কে নির্দিষ্ট range-এর মধ্যে আটকে রাখলে অস্বাভাবিক অবস্থান এড়ানো যায়।"""
    global cam_angle, cam_height

    # Move camera up (UP arrow key)
    if key == GLUT_KEY_UP:
        cam_height += 20
        if cam_height > 1200:
            cam_height = 1200

    # Move camera down (DOWN arrow key)
    if key == GLUT_KEY_DOWN:
        cam_height -= 20
        if cam_height < 60:
            cam_height = 60

    # moving camera left (LEFT arrow key)
    if key == GLUT_KEY_LEFT:
        cam_angle -= 3

    # moving camera right (RIGHT arrow key)
    if key == GLUT_KEY_RIGHT:
        cam_angle += 3


def mouseListener(button, state, x, y):
    """Handles mouse inputs for firing bullets (left click) and toggling camera mode (right click).

বাংলা ব্যাখ্যা:
Mouse input পরিচালনা করে। Left click করলে player-এর gun-এর মুখ থেকে একটি bullet তৈরি হয়। bullet-এর প্রাথমিক X/Y position player position ও gun angle দিয়ে হিসাব করা হয় এবং bullet-এর সঙ্গে Z position ও firing angle রাখা হয়। Right click করলে first-person camera mode চালু বা বন্ধ হয়। Game over হলে নতুন bullet তৈরি হয় না।

Theory:
- Mouse Event Callback: mouse button press/release হলে GLUT এই function চালায়।
- Projectile Initialization: bullet-এর position ও direction সংরক্ষণ করে পরবর্তী update-এ তার movement হিসাব করা হয়।
- First-person Camera: camera player-এর দৃষ্টিকোণ থেকে scene দেখায়।"""
    global first_person

    # Left mouse button fires a bullet from the tip of the gun
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        if not game_over:
            r = math.radians(player_angle)
            bullets.append([player_pos[0] + 70 * math.cos(r),
                            player_pos[1] + 70 * math.sin(r),
                            GUN_Z, player_angle])

    # Right mouse button toggles camera tracking mode
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        first_person = not first_person


def setupCamera():
    """Configures the camera's projection and view settings.
    Uses a perspective projection and positions the camera to look at the target.

বাংলা ব্যাখ্যা:
এই ফাংশন camera ও projection configure করে। প্রথমে perspective projection সেট করা হয়। first_person True হলে camera player-এর পেছনে অবস্থান করে এবং gun যে দিকে তাক করা, সেই দিকে তাকায়। cheat mode-এ cheat vision বন্ধ থাকলে fp_locked_angle ব্যবহার করে camera angle স্থির রাখা হয়। অন্যথায় third-person camera cam_angle, cam_radius ও cam_height ব্যবহার করে arena-র কেন্দ্রের দিকে তাকায়।

Theory:
- Perspective Projection: দূরের object তুলনামূলক ছোট দেখায়; 3D game-এর depth অনুভূতি তৈরি করে।
- gluPerspective(): field of view, aspect ratio, near plane ও far plane নির্ধারণ করে।
- gluLookAt(): camera position, target এবং up-vector দিয়ে view matrix তৈরি করে।
- Camera Modes: first-person player-এর কাছ থেকে view দেয়; third-person বাইরে থেকে player-কে দেখায়।"""
    glMatrixMode(GL_PROJECTION)  # Switch to projection matrix mode
    glLoadIdentity()  # Reset the projection matrix
    # Set up a perspective projection (field of view, aspect ratio, near clip, far clip)
    gluPerspective(fovY, 1.25, 0.1, 3000)  # aspect ratio = 1000 / 800 = 1.25
    glMatrixMode(GL_MODELVIEW)  # Switch to model-view matrix mode
    glLoadIdentity()  # Reset the model-view matrix

    if first_person:
        # camera sits behind the player and looks where the gun points
        if cheat_mode and not cheat_vision:
            a = fp_locked_angle
        else:
            a = player_angle
        r = math.radians(a)
        gluLookAt(player_pos[0] - 90 * math.cos(r), player_pos[1] - 90 * math.sin(r), 150,
                  player_pos[0] + 300 * math.cos(r), player_pos[1] + 300 * math.sin(r), 80,
                  0, 0, 1)
    else:
        r = math.radians(cam_angle)
        gluLookAt(cam_radius * math.cos(r), cam_radius * math.sin(r), cam_height,  # Camera position
                  0, 0, 0,  # Look-at target
                  0, 0, 1)  # Up vector (z-axis)


def idle():
    """Idle function that runs continuously:
    - updates bullets, enemies and cheat mode using delta time
    - Triggers screen redraw for real-time updates.

বাংলা ব্যাখ্যা:
এটি game-এর মূল update loop। GLUT idle অবস্থায় বারবার function-টি চালায়। time.perf_counter() দিয়ে আগের frame থেকে কত সময় পার হয়েছে (delta time বা dt) তা বের করা হয়। জীবিত নয় এমন enemy-কে player থেকে দূরে random position-এ respawn করা হয়। Game চললে pulse animation update হয়। Cheat mode-এ gun ঘোরে এবং enemy-র দিকে তাক হলে স্বয়ংক্রিয়ভাবে bullet ছোড়ে। এরপর bullet-গুলোর position update করে enemy-র সঙ্গে collision পরীক্ষা করা হয়। hit হলে score বাড়ে এবং enemy respawn-এর জন্য inactive হয়; arena ছাড়িয়ে গেলে bullet missed count বাড়ে। Enemy player-এর দিকে এগিয়ে আসে; খুব কাছে এলে player life কমে। life শূন্য হলে অথবা missed bullet 10 হলে game over হয়। শেষে glutPostRedisplay() নতুন frame আঁকার অনুরোধ করে।

Theory:
- Game Loop: প্রতি iteration-এ input/state update এবং rendering-এর জন্য redraw request করা হয়।
- Delta Time: speed × dt দিয়ে movement হিসাব করায় frame rate ভিন্ন হলেও movement তুলনামূলক স্থিতিশীল থাকে।
- Random Spawn: random.uniform() দিয়ে enemy-র নতুন coordinate তৈরি হয়।
- Trigonometry: angle, sin() ও cos() দিয়ে bullet direction এবং movement হিসাব করা হয়।
- Collision Detection: দুই object-এর center-এর squared distance radius-এর squared মানের চেয়ে ছোট হলে collision ধরা হয়। এখানে 3D distance-এর X, Y ও Z component পরীক্ষা করা হয়েছে।
- Normalized Direction: dx/d এবং dy/d দিয়ে enemy-কে player-এর দিকে unit direction-এ চালানো হয়।
- Safe List Removal: bullets list উল্টো দিক থেকে traverse করে pop() করা হয়েছে, যাতে element remove করলে পরবর্তী index নষ্ট না হয়।
- Game Over Condition: player life শেষ অথবা missed bullet সীমা পার হলে game বন্ধ অবস্থায় যায়।"""
    global last_time, pulse_time, player_angle
    global player_life, game_score, bullets_missed, game_over

    # time since the last frame (delta time)
    now = time.perf_counter()
    dt = now - last_time
    last_time = now
    if dt > 0.05:
        dt = 0.05

    # ---- give every "dead" enemy a new random spot, far from the player ----
    for e in enemies:
        if not e[3]:
            while True:
                x = random.uniform(-GRID_LENGTH + 80, GRID_LENGTH - 80)
                y = random.uniform(-GRID_LENGTH + 80, GRID_LENGTH - 80)
                d = math.sqrt((x - player_pos[0]) ** 2 + (y - player_pos[1]) ** 2)
                if d > 350:
                    break
            e[0] = x
            e[1] = y
            e[3] = True
            e[4] = False

    if not game_over:
        pulse_time += dt

        # ---- cheat mode: spin the gun, shoot each enemy once per pass ----
        if cheat_mode:
            step = CHEAT_TURN * dt
            player_angle += step
            for e in enemies:
                if not e[3]:
                    continue
                dx = e[0] - player_pos[0]
                dy = e[1] - player_pos[1]
                d = math.sqrt(dx * dx + dy * dy)
                bearing = math.degrees(math.atan2(dy, dx))
                diff = abs((player_angle - bearing + 180) % 360 - 180)
                tol = max(math.degrees(math.atan(18 / d)), step)
                if diff > 20:
                    e[4] = False            # gun moved away: ready for the next pass
                elif diff <= tol and not e[4]:
                    r = math.radians(player_angle)
                    bullets.append([player_pos[0] + 70 * math.cos(r),
                                    player_pos[1] + 70 * math.sin(r),
                                    GUN_Z, player_angle])
                    e[4] = True

        # ---- bullets (loop backwards so pop(i) is safe) ----
        i = len(bullets) - 1
        while i >= 0:
            b = bullets[i]
            r = math.radians(b[3])
            b[0] += BULLET_SPEED * dt * math.cos(r)
            b[1] += BULLET_SPEED * dt * math.sin(r)

            hit = False
            for e in enemies:
                if not e[3]:
                    continue
                s = 1 + 0.3 * math.sin(pulse_time * 3 + e[2])
                dx = b[0] - e[0]
                dy = b[1] - e[1]
                dz = b[2] - ENEMY_Z
                limit = ENEMY_R * s + 5
                if dx * dx + dy * dy + dz * dz < limit * limit:
                    game_score += 1
                    e[3] = False        # respawns at the top of the next idle()
                    hit = True
                    break

            if hit:
                bullets.pop(i)
            elif abs(b[0]) > GRID_LENGTH or abs(b[1]) > GRID_LENGTH:
                bullets.pop(i)
                bullets_missed += 1
            i -= 1

        # ---- enemies chase the player ----
        for e in enemies:
            if not e[3]:
                continue
            dx = player_pos[0] - e[0]
            dy = player_pos[1] - e[1]
            d = math.sqrt(dx * dx + dy * dy)
            if d < 50:
                player_life -= 1
                e[3] = False
            else:
                e[0] += dx / d * ENEMY_SPEED * dt
                e[1] += dy / d * ENEMY_SPEED * dt

        # ---- game over check ----
        if player_life <= 0 or bullets_missed >= 10:
            if player_life < 0:
                player_life = 0
            game_over = True

    glutPostRedisplay()


def showScreen():
    """Display function to render the game scene:
    - Clears the screen and sets up the camera.
    - Draws everything of the screen

বাংলা ব্যাখ্যা:
এটি display callback, অর্থাৎ প্রতিবার নতুন frame আঁকার সময় GLUT এই function চালায়। প্রথমে color ও depth buffer clear করা হয় এবং viewport নির্ধারণ করা হয়। setupCamera() দিয়ে camera configure করে draw_shapes() দিয়ে floor, wall, player, enemy ও bullet আঁকা হয়। এরপর screen-এর নির্দিষ্ট জায়গায় player life, score ও missed bullet দেখানো হয়। Game over হলে restart message দেখানো হয়। glutSwapBuffers() back buffer-এ আঁকা সম্পূর্ণ frame-টি সামনে দেখায়।

Theory:
- Rendering Pipeline: scene clear → camera setup → object drawing → UI text → buffer swap।
- Depth Buffer: 3D object-এর কোন অংশ সামনে বা পেছনে তা নির্ধারণে সাহায্য করে।
- Double Buffering: একটি buffer-এ frame আঁকার সময় অন্যটি screen-এ দেখানো হয়; শেষে swap হওয়ায় flicker কমে।
- Viewport: window-এর কোন অংশে rendering হবে তা নির্ধারণ করে।"""
    # Clear color and depth buffers
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()  # Reset modelview matrix
    glViewport(0, 0, 1000, 800)  # Set viewport size

    setupCamera()  # Configure camera perspective

    draw_shapes()  # floor, walls, enemies, player, bullets

    # Display game info text at a fixed screen position
    draw_text(10, 770, f"Player Life Remaining: {player_life}")
    draw_text(10, 740, f"Game Score: {game_score}")
    draw_text(10, 710, f"Player Bullet Missed: {bullets_missed}")
    if game_over:
        draw_text(10, 680, f"Game Is Over. Your Score is {game_score}. Press 'R' to RESTART the game.")

    # Swap buffers for smooth rendering (double buffering)
    glutSwapBuffers()


# Main function to set up OpenGL window and loop
def main():
    """বাংলা ব্যাখ্যা:
এটি program-এর entry point এবং OpenGL/GLUT window তৈরি ও callback register করে। glutInit() GLUT initialize করে। display mode-এ double buffering, RGB color এবং depth buffer চালু করা হয়। এরপর 1000×800 window তৈরি করা হয় এবং gluNewQuadric() দিয়ে sphere/cylinder আঁকার জন্য quadric object তৈরি হয়। Display, keyboard, special-key, mouse এবং idle callback register করার পর glutMainLoop() event loop শুরু করে।

Theory:
- Entry Point: if __name__ == "__main__": শর্তে file সরাসরি run করলে main() চালু হয়; অন্য file থেকে import করলে স্বয়ংক্রিয়ভাবে চলে না।
- Initialization: graphics context ও window তৈরির প্রাথমিক ধাপ।
- Callback Registration: কোন event ঘটলে কোন function চলবে তা GLUT-কে জানানো।
- Event Loop: glutMainLoop() program-কে event গ্রহণ ও screen update করার মধ্যে সচল রাখে."""
    global quad
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)  # Double buffering, RGB color, depth buffer
    glutInitWindowSize(1000, 800)  # Window size
    glutInitWindowPosition(0, 0)  # Window position
    wind = glutCreateWindow(b"Bullet Frenzy")  # Create the window

    quad = gluNewQuadric()

    glutDisplayFunc(showScreen)  # Register display function
    glutKeyboardFunc(keyboardListener)  # Register keyboard listener
    glutSpecialFunc(specialKeyListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)  # game updates run here

    glutMainLoop()  # Enter the GLUT main loop


if __name__ == "__main__":
    main()
