import board
import time
import random
from adafruit_matrixportal.matrix import Matrix
import displayio
import gc

DEFAULT_COLORS = [
    16711680,  # Red
    16744448,  # Orange-Red
    16776960,  # Yellow
    65280,     # Green
    65535,     # Cyan
    255,       # Blue
    8388863,   # Light Blue
    16711935,  # Magenta
    16777215,  # White
    16761024,  # Orange
    12648384,  # Pink
    12632319   # Light Pink
]

# Configuration
CHANGE_INTERVAL = 5  # Seconds between attribute changes

def generate_random_size():
    """Generate a random sparkle size, weighted toward 1"""
    rand = random.random()
    if rand < 0.5:  # 50% chance
        return 1
    elif rand < 0.7:  # 20% chance
        return 2
    elif rand < 0.85:  # 15% chance
        return 3
    elif rand < 0.95:  # 10% chance
        return 4
    else:  # 5% chance
        return 5

def generate_random_speed():
    """Generate a random animation speed"""
    return random.randint(50, 150)

def generate_random_colors():
    """Generate a random color palette"""
    num_colors = random.randint(1, 12)
    available_colors = DEFAULT_COLORS[:]
    colors = []
    for _ in range(num_colors):
        idx = random.randint(0, len(available_colors) - 1)
        colors.append(available_colors.pop(idx))
    return colors

def generate_random_sparkle_count():
    """Generate a random number of sparkles"""
    return random.randint(5, 25)

# Start with initial random settings
NUM_SPARKLES = generate_random_sparkle_count()
SPARKLE_SIZE = generate_random_size()
RAINBOW_COLORS = generate_random_colors()
SPEED = generate_random_speed()

print(f"Starting with {NUM_SPARKLES} sparkles, size {SPARKLE_SIZE}, speed {SPEED}ms, and {len(RAINBOW_COLORS)} colors")

def rgb_to_gbr(color):
    # Extract RGB components
    r = (color >> 16) & 0xFF
    g = (color >> 8) & 0xFF
    b = color & 0xFF
    # Combine in BGR format
    return (b << 16) | (g << 8) | r

MATRIX_WIDTH = 64
MATRIX_HEIGHT = 64
matrix = Matrix(width=MATRIX_WIDTH, height=MATRIX_HEIGHT)
display = matrix.display

root_group = displayio.Group()
display.root_group = root_group

sparkles_group = displayio.Group()
root_group.append(sparkles_group)

# Add padding to keep sparkles away from edges
EDGE_PADDING = 0

class Sparkle:
    def __init__(self, size, colors, color_palettes):
        self.size = size
        self.colors = colors
        self.palettes = color_palettes
        self.current_x = random.randint(EDGE_PADDING, MATRIX_WIDTH - size - EDGE_PADDING)
        self.current_y = random.randint(EDGE_PADDING, MATRIX_HEIGHT - size - EDGE_PADDING)
        self.tilegrid = None
        self.color_index = random.randint(0, len(colors) - 1)
    
    def update(self):
        # Keep sparkles away from edges
        self.current_x = random.randint(EDGE_PADDING, MATRIX_WIDTH - self.size - EDGE_PADDING)
        self.current_y = random.randint(EDGE_PADDING, MATRIX_HEIGHT - self.size - EDGE_PADDING)
        
        # Update color
        self.color_index = (self.color_index + 1) % len(self.colors)
        if self.tilegrid:
            self.tilegrid.x = self.current_x
            self.tilegrid.y = self.current_y
            self.tilegrid.pixel_shader = self.palettes[self.color_index]

# Create bitmap for sparkle
def create_sparkle_bitmap(size):
    bitmap = displayio.Bitmap(size, size, 2)
    if size == 1:
        bitmap[0, 0] = 1
    else:
        for x in range(size):
            for y in range(size):
                bitmap[x, y] = 1
    return bitmap

def create_palettes():
    """Create palettes for current colors"""
    palettes = []
    for color in RAINBOW_COLORS:
        pal = displayio.Palette(2)
        pal[0] = 0x000000  # Background color (black)
        pal[1] = rgb_to_gbr(color)  # Convert RGB to BGR
        palettes.append(pal)
    return palettes

def initialize_sparkles():
    """Initialize or reinitialize all sparkles with current theme"""
    global sparkle_pool, sparkle_bitmap, palettes
        
    # Clear existing sparkles
    while len(sparkles_group) > 0:
        sparkles_group.pop()
    
    # Create new bitmap for current sparkle size
    sparkle_bitmap = create_sparkle_bitmap(SPARKLE_SIZE)
    
    # Create palettes for current colors
    palettes = create_palettes()
    
    # Create sparkle pool
    sparkle_pool = [Sparkle(SPARKLE_SIZE, RAINBOW_COLORS, palettes) for _ in range(NUM_SPARKLES)]
    
    # Add sparkles to display
    for sparkle in sparkle_pool:
        sparkle.tilegrid = displayio.TileGrid(
            sparkle_bitmap,
            pixel_shader=sparkle.palettes[sparkle.color_index],
            x=sparkle.current_x,
            y=sparkle.current_y
        )
        sparkles_group.append(sparkle.tilegrid)

def change_size(new_size):
    """Change sparkle size - requires full reinitialization"""
    global SPARKLE_SIZE, sparkle_bitmap
    SPARKLE_SIZE = new_size
    print(f"Changing size to {SPARKLE_SIZE}")
    initialize_sparkles()

def change_speed(new_speed):
    """Change animation speed - no reinitialization needed"""
    global SPEED
    SPEED = new_speed
    print(f"Changing speed to {SPEED}ms")

def change_colors(new_colors):
    """Change color palette - update all sparkles"""
    global RAINBOW_COLORS, palettes
    RAINBOW_COLORS = new_colors
    palettes = create_palettes()
    print(f"Changing number of colors to {len(RAINBOW_COLORS)}")
    
    # Update all existing sparkles with new colors and palettes
    for sparkle in sparkle_pool:
        sparkle.colors = RAINBOW_COLORS
        sparkle.palettes = palettes
        # Reset color index if it's now out of range
        if sparkle.color_index >= len(RAINBOW_COLORS):
            sparkle.color_index = 0

def change_sparkle_count(new_count):
    """Change number of sparkles - add or remove as needed"""
    global NUM_SPARKLES, sparkle_pool, sparkle_bitmap, palettes
    NUM_SPARKLES = new_count
    print(f"Changing sparkle count to {NUM_SPARKLES}")
    
    current_count = len(sparkle_pool)
    
    if NUM_SPARKLES > current_count:
        # Add more sparkles
        sparkle_bitmap = create_sparkle_bitmap(SPARKLE_SIZE)
        for _ in range(NUM_SPARKLES - current_count):
            sparkle = Sparkle(SPARKLE_SIZE, RAINBOW_COLORS, palettes)
            sparkle.tilegrid = displayio.TileGrid(
                sparkle_bitmap,
                pixel_shader=sparkle.palettes[sparkle.color_index],
                x=sparkle.current_x,
                y=sparkle.current_y
            )
            sparkles_group.append(sparkle.tilegrid)
            sparkle_pool.append(sparkle)
    elif NUM_SPARKLES < current_count:
        # Remove sparkles
        for _ in range(current_count - NUM_SPARKLES):
            sparkle = sparkle_pool.pop()
            sparkles_group.remove(sparkle.tilegrid)
    
# Initialize sparkle_pool as empty list first
sparkle_pool = []

# Initialize with first theme
initialize_sparkles()

# Initialize timer and attribute cycle
last_change = time.monotonic()
current_attribute = 0  # 0=size, 1=speed, 2=colors, 3=count

while True:
    try:
        current_time = time.monotonic()
        
        # Check if it's time to change an attribute
        if current_time - last_change >= CHANGE_INTERVAL:
            # Cycle through attributes in order
            if current_attribute == 0:
                change_size(generate_random_size())
                gc.collect()
            elif current_attribute == 1:
                change_speed(generate_random_speed())
            elif current_attribute == 2:
                change_colors(generate_random_colors())
                gc.collect()
            elif current_attribute == 3:
                change_sparkle_count(generate_random_sparkle_count())
                gc.collect()
            
            # Move to next attribute (cycle 0-3)
            current_attribute = (current_attribute + 1) % 4
            last_change = current_time
        
        # Update all sparkles
        for sparkle in sparkle_pool:
            sparkle.update()
        
        # Convert milliseconds to seconds for sleep    
        time.sleep(SPEED / 1000)
            
    except Exception as e:
        print(f"Error in main loop: {e}")
        import traceback
        traceback.print_exception(e)
        time.sleep(0.5)