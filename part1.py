FILES['build.gradle'] = r'''plugins { id 'fabric-loom' version '1.14-SNAPSHOT' }
version = '3.0.0'
group = 'com.falcon'
base { archivesName = 'falcon-client' }
fabricApi {
    configureTests {
        createSourceSet = true
        modId = 'falcon-test'
        enableGameTests = false
        enableClientGameTests = true
        eula = true
    }
}
dependencies {
    minecraft 'com.mojang:minecraft:1.21.11'
    mappings 'net.fabricmc:yarn:1.21.11+build.4:v2'
    modImplementation 'net.fabricmc:fabric-loader:0.18.4'
    modImplementation 'net.fabricmc.fabric-api:fabric-api:0.141.3+1.21.11'
}
java { toolchain { languageVersion = JavaLanguageVersion.of(21) } }
'''
FILES['gradle.properties'] = r'''org.gradle.jvmargs=-Xmx2G
'''
FILES['settings.gradle'] = r'''pluginManagement {
    repositories {
        maven { url = 'https://maven.fabricmc.net/' }
        mavenCentral()
        gradlePluginPortal()
    }
}
rootProject.name = 'falcon-client'
'''
FILES['src/main/java/com/falcon/AimAssist.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;

/** Turns gently toward a nearby mob while you attack. Never targets players. */
final class AimAssist {
    private static long last;

    private AimAssist() {}

    static void frame(MinecraftClient c) {
        long now = System.nanoTime();
        float seconds = Math.min(0.1f, (now - last) / 1.0e9f);
        last = now;
        if (!Module.AIM_ASSIST.on || c.player == null || c.world == null || c.currentScreen != null
                || !c.options.attackKey.isPressed() || !Falcon.espAllowed(c)) return;

        Vec3d eye = c.player.getEyePos();
        double best = 30.0;
        float yawStep = 0.0f, pitchStep = 0.0f;
        for (Entity e : c.world.getEntities()) {
            if (!(e instanceof MobEntity mob) || !mob.isAlive() || mob.isInvisible()
                    || c.player.squaredDistanceTo(mob) > 25.0 || !c.player.canSee(mob)) continue;
            Vec3d to = mob.getBoundingBox().getCenter().subtract(eye);
            float yaw = (float) Math.toDegrees(Math.atan2(to.z, to.x)) - 90.0f;
            float pitch = (float) -Math.toDegrees(Math.atan2(to.y, Math.sqrt(to.x * to.x + to.z * to.z)));
            float dy = MathHelper.wrapDegrees(yaw - c.player.getYaw());
            float dp = pitch - c.player.getPitch();
            double off = Math.sqrt(dy * dy + dp * dp);
            if (off < best) {
                best = off;
                yawStep = dy;
                pitchStep = dp;
            }
        }
        float part = Math.min(1.0f, seconds * 6.0f);
        c.player.setYaw(c.player.getYaw() + yawStep * part);
        c.player.setPitch(MathHelper.clamp(c.player.getPitch() + pitchStep * part, -90.0f, 90.0f));
    }
}
'''
FILES['src/main/java/com/falcon/BlockEspScreen.java'] = r'''package com.falcon;

import net.minecraft.client.gui.Click;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;

/** Pick which blocks to highlight. Tap a block to toggle it, tap its colour square to change colour. */
public class BlockEspScreen extends Screen {
    private static final int PER_PAGE = 16;
    private static int page;
    private final Screen parent;

    public BlockEspScreen(Screen parent) {
        super(Text.literal("Block ESP"));
        this.parent = parent;
    }

    private static int pages() {
        return (EspBlock.values().length + PER_PAGE - 1) / PER_PAGE;
    }

    private int left() {
        return width / 2 - 162;
    }

    private int top() {
        return Math.max(2, height / 2 - 108);
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) {
        ctx.fillGradient(0, 0, width, height, 0xC0000000, 0xD0240508);
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        super.render(ctx, mx, my, delta);
        int l = left(), t = top();
        Ui.window(ctx, l, t - 7, 324, 223, "BLOCK ESP", "Page " + (page + 1) + "/" + pages());

        EspBlock[] all = EspBlock.values();
        for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < all.length; i++) {
            EspBlock b = all[page * PER_PAGE + i];
            int x = l + 4 + (i % 2) * 160, y = t + 22 + (i / 2) * 20;
            Ui.round(ctx, x, y, 156, 18, Ui.in(mx, my, x, y, 156, 18) ? Ui.HOVER : Ui.ROW);
            if (b.on) ctx.fill(x, y, x + 2, y + 18, EspBlock.COLORS[b.color]);
            ctx.drawItem(new ItemStack(b.icon), x + 4, y + 1);
            ctx.drawTextWithShadow(textRenderer, b.label, x + 23, y + 5, b.on ? Ui.TEXT : Ui.MUTED);
            ctx.fill(x + 120, y + 3, x + 132, y + 15, Ui.TEXT);
            ctx.fill(x + 121, y + 4, x + 131, y + 14, EspBlock.COLORS[b.color]);
            Ui.toggle(ctx, x + 134, y + 4, b.on);
        }
        ctx.drawCenteredTextWithShadow(textRenderer, "Tap the colour square to change colour", width / 2, t + 185, Ui.MUTED);
        Ui.button(ctx, l + 4, t + 196, 80, 17, "< Prev", false, mx, my);
        Ui.button(ctx, width / 2 - 40, t + 196, 80, 17, "Back", false, mx, my);
        Ui.button(ctx, l + 240, t + 196, 80, 17, "Next >", false, mx, my);
    }

    @Override
    public boolean mouseClicked(Click click, boolean doubled) {
        double mx = click.x(), my = click.y();
        int l = left(), t = top();
        EspBlock[] all = EspBlock.values();
        for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < all.length; i++) {
            EspBlock b = all[page * PER_PAGE + i];
            int x = l + 4 + (i % 2) * 160, y = t + 22 + (i / 2) * 20;
            if (!Ui.in(mx, my, x, y, 156, 18)) continue;
            if (Ui.in(mx, my, x + 116, y, 18, 18)) {
                b.color = (b.color + 1) % EspBlock.COLORS.length;
                Ui.click(1.2f);
            } else {
                b.on = !b.on;
                Ui.click(b.on ? 1.4f : 0.7f);
            }
            Esp.reset();
            Falcon.save();
            return true;
        }
        if (Ui.in(mx, my, l + 4, t + 196, 80, 17)) {
            page = (page + pages() - 1) % pages();
        } else if (Ui.in(mx, my, l + 240, t + 196, 80, 17)) {
            page = (page + 1) % pages();
        } else if (Ui.in(mx, my, width / 2 - 40, t + 196, 80, 17)) {
            close();
        } else {
            return super.mouseClicked(click, doubled);
        }
        Ui.click(1.0f);
        return true;
    }

    @Override
    public void close() {
        client.setScreen(parent);
    }
}
'''
FILES['src/main/java/com/falcon/Effects.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.DrawStyle;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.particle.SimpleParticleType;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.world.debug.gizmo.GizmoDrawing;

/** Everything that reacts to what happens in the game. */
public final class Effects {
    private static final int[] COLORS = {0xFFFF3B3B, 0xFF00E5FF, 0xFF39FF14, 0xFFFFE600, 0xFFFF4FD8, 0xFFA855F7, 0xFFFFFFFF};
    private static final String[] DISCS = {"pigstep", "cat", "otherside", "chirp", "mall"};

    static LivingEntity target;
    static long hitAt, damageAt, popAt;
    static float damage, tps = -1;
    static double distance = -1;
    static String popped = "";
    private static float lastHealth;
    private static long lastTime, lastNanos;
    private static float zoom = 1.0f;
    private static long zoomNanos;
    private static SoundInstance music;
    private static int musicTrack = -1;

    private Effects() {}

    static void hit(MinecraftClient c, LivingEntity entity) {
        if (entity != target) lastHealth = entity.getHealth();
        target = entity;
        hitAt = System.currentTimeMillis();
        distance = Math.sqrt(entity.getBoundingBox().squaredMagnitude(c.player.getEyePos()));
        if (Module.HIT_SOUND.on) {
            Falcon.hits++;
            Sounds.play(Sounds.Event.HIT);
        }
        if (Module.HIT_PARTICLES.on) {
            SimpleParticleType[] types = {ParticleTypes.CRIT, ParticleTypes.ENCHANTED_HIT, ParticleTypes.HEART,
                    ParticleTypes.FLAME, ParticleTypes.ELECTRIC_SPARK};
            c.particleManager.addEmitter(entity, types[Module.HIT_PARTICLES.value]);
        }
    }

    private static void killed(MinecraftClient c, LivingEntity entity) {
        if (Module.KILL_SOUND.on) {
            Falcon.kills++;
            Sounds.play(Sounds.Event.KILL);
        }
        if (Module.KILL_EFFECT.on) {
            SimpleParticleType[] types = {ParticleTypes.TOTEM_OF_UNDYING, ParticleTypes.FIREWORK, ParticleTypes.SOUL,
                    ParticleTypes.HEART, ParticleTypes.END_ROD};
            for (int i = 0; i < 40; i++) {
                double a = i * 0.7, up = (i % 8) * 0.04;
                c.particleManager.addParticle(types[Module.KILL_EFFECT.value], entity.getX(), entity.getBodyY(0.5),
                        entity.getZ(), Math.cos(a) * 0.15, up, Math.sin(a) * 0.15);
            }
        }
    }

    static void tick(MinecraftClient c, int ticks) {
        if (target != null) {
            float health = target.getHealth();
            if (health < lastHealth) {
                damage = lastHealth - health;
                damageAt = System.currentTimeMillis();
            }
            lastHealth = health;
            if (target.isDead()) {
                killed(c, target);
                target = null;
            } else if (target.isRemoved() || System.currentTimeMillis() - hitAt > 5000) {
                target = null;
            }
        }
        if (Module.MINE_SOUND.on && ticks % 4 == 0 && c.interactionManager != null && c.interactionManager.isBreakingBlock()) {
            Sounds.play(Sounds.Event.MINE);
        }
        try (var scope = c.newGizmoScope()) {
            if (Module.BLOCK_OUTLINE.on && c.crosshairTarget instanceof BlockHitResult hit
                    && hit.getType() == HitResult.Type.BLOCK) {
                GizmoDrawing.box(hit.getBlockPos(), 0.005f, DrawStyle.stroked(COLORS[Module.BLOCK_OUTLINE.value], 3.0f));
            }
            if (Module.HIT_COLOR.on && target != null && System.currentTimeMillis() - hitAt < 350) {
                GizmoDrawing.box(target.getBoundingBox(), DrawStyle.filled(0x70000000 | COLORS[Module.HIT_COLOR.value] & 0xFFFFFF));
            }
        }
    }

    /** Called when the server says an entity used a totem. */
    public static void totem(Entity entity) {
        if (!Module.TOTEM_POP.on) return;
        popped = entity.getName().getString();
        popAt = System.currentTimeMillis();
        Falcon.pops++;
        Sounds.raw("block.amethyst_block.chime", 1.0f);
    }

    /** Called for the time packet the server sends every second. */
    public static void serverTime(long time) {
        long now = System.nanoTime();
        double seconds = (now - lastNanos) / 1.0e9;
        if (lastNanos != 0 && seconds > 0.5 && seconds < 30 && time > lastTime) {
            tps = (float) Math.min(20.0, (time - lastTime) / seconds);
        }
        lastTime = time;
        lastNanos = now;
    }

    static void leftWorld() {
        target = null;
        tps = -1;
        lastNanos = 0;
        distance = -1;
    }

    /** Field of view multiplier for the zoom key. */
    public static float zoom() {
        long now = System.nanoTime();
        float seconds = Math.min(0.1f, (now - zoomNanos) / 1.0e9f);
        zoomNanos = now;
        float wanted = Module.ZOOM.on && Falcon.zoomHeld() ? 0.3f : 1.0f;
        zoom = Module.SMOOTH_ZOOM.on ? zoom + (wanted - zoom) * Math.min(1.0f, seconds * 10.0f) : wanted;
        return zoom;
    }

    static void music(MinecraftClient c) {
        boolean wanted = Module.MENU_MUSIC.on && (c.currentScreen instanceof MenuScreen
                || c.currentScreen instanceof BlockEspScreen || c.currentScreen instanceof SoundScreen);
        if (music != null && (!wanted || musicTrack != Module.MENU_MUSIC.value)) {
            c.getSoundManager().stop(music);
            music = null;
        }
        if (wanted && music == null) {
            musicTrack = Module.MENU_MUSIC.value;
            music = PositionedSoundInstance.ui(SoundEvent.of(Identifier.ofVanilla("music_disc." + DISCS[musicTrack])),
                    1.0f, 0.5f);
            c.getSoundManager().play(music);
        }
    }
}
'''
FILES['src/main/java/com/falcon/Esp.java'] = r'''package com.falcon;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.DrawStyle;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.Monster;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.Registries;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.chunk.ChunkSection;
import net.minecraft.world.chunk.WorldChunk;
import net.minecraft.world.debug.gizmo.GizmoDrawing;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Block and entity boxes. Singleplayer, or servers where you are op. */
public final class Esp {
    private static final int RADIUS = 2, MAX_BOXES = 128;

    private record Found(BlockPos pos, EspBlock type) {}

    private static final Map<Long, List<Found>> CHUNKS = new HashMap<>();
    private static final Map<Block, EspBlock> TYPES = new HashMap<>();
    private static List<Found> nearest = List.of();
    private static ClientWorld world;
    private static int cursor;
    private static boolean typesBuilt;

    public static int boxCount() {
        return nearest.size();
    }

    private Esp() {}

    /** Forget scan results, for example after the block selection changes. */
    public static void reset() {
        TYPES.clear();
        typesBuilt = false;
        CHUNKS.clear();
        nearest = List.of();
        cursor = 0;
    }

    static void tick(MinecraftClient c) {
        if (c.world != world) {
            world = c.world;
            reset();
        }
        if (!Falcon.espAllowed(c) || !(Module.BLOCK_ESP.on || Module.ENTITY_HIGHLIGHT.on)) return;
        if (Module.BLOCK_ESP.on) scan(c);
        try (var scope = c.newGizmoScope()) {
            if (Module.BLOCK_ESP.on) {
                for (Found f : nearest) {
                    GizmoDrawing.box(f.pos(), DrawStyle.stroked(EspBlock.COLORS[f.type().color], 3.0f)).ignoreOcclusion();
                }
            }
            if (Module.ENTITY_HIGHLIGHT.on) {
                for (Entity e : c.world.getEntities()) {
                    if (e == c.player) continue;
                    int color;
                    if (e instanceof PlayerEntity) color = 0xFFFF3B3B;
                    else if (e instanceof Monster) color = 0xFFFF8C00;
                    else if (e instanceof LivingEntity) color = 0xFF39FF14;
                    else if (e instanceof ItemEntity) color = 0xFFFFE600;
                    else continue;
                    GizmoDrawing.box(e.getBoundingBox(), DrawStyle.stroked(color, 2.5f)).ignoreOcclusion();
                }
            }
        }
    }

    /** One chunk per tick, so weak phones do not stutter. */
    private static void scan(MinecraftClient c) {
        if (!typesBuilt) {
            typesBuilt = true;
            for (Block b : Registries.BLOCK) {
                for (EspBlock type : EspBlock.values()) {
                    if (type.on && type.match.test(b)) TYPES.put(b, type);
                }
            }
        }
        int side = RADIUS * 2 + 1;
        int step = cursor++ % (side * side);
        int x = c.player.getChunkPos().x + step % side - RADIUS;
        int z = c.player.getChunkPos().z + step / side - RADIUS;
        CHUNKS.put(ChunkPos.toLong(x, z), find(c.world.getChunk(x, z), x, z));
        if (cursor % 5 == 0) sort(c);
    }

    private static List<Found> find(WorldChunk chunk, int cx, int cz) {
        List<Found> found = new ArrayList<>();
        ChunkSection[] sections = chunk.getSectionArray();
        for (int i = 0; i < sections.length; i++) {
            ChunkSection section = sections[i];
            if (section.isEmpty() || !section.hasAny(s -> TYPES.containsKey(s.getBlock()))) continue;
            int baseY = chunk.sectionIndexToCoord(i) << 4;
            for (int x = 0; x < 16; x++) {
                for (int y = 0; y < 16; y++) {
                    for (int z = 0; z < 16; z++) {
                        BlockState state = section.getBlockState(x, y, z);
                        EspBlock type = TYPES.get(state.getBlock());
                        if (type != null) found.add(new Found(new BlockPos((cx << 4) + x, baseY + y, (cz << 4) + z), type));
                    }
                }
            }
        }
        return found;
    }

    private static void sort(MinecraftClient c) {
        int px = c.player.getChunkPos().x, pz = c.player.getChunkPos().z;
        CHUNKS.keySet().removeIf(key -> Math.abs(ChunkPos.getPackedX(key) - px) > RADIUS
                || Math.abs(ChunkPos.getPackedZ(key) - pz) > RADIUS);
        BlockPos me = c.player.getBlockPos();
        nearest = CHUNKS.values().stream().flatMap(List::stream)
                .sorted(Comparator.comparingDouble(f -> f.pos().getSquaredDistance(me)))
                .limit(MAX_BOXES).toList();
    }
}
'''
FILES['src/main/java/com/falcon/EspBlock.java'] = r'''package com.falcon;

import net.minecraft.block.BedBlock;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.block.ShulkerBoxBlock;

import java.util.List;
import java.util.function.Predicate;

public enum EspBlock {
    DIAMOND("Diamond ore", 0, true, Blocks.DIAMOND_ORE, is(Blocks.DIAMOND_ORE, Blocks.DEEPSLATE_DIAMOND_ORE)),
    DEBRIS("Ancient debris", 3, true, Blocks.ANCIENT_DEBRIS, is(Blocks.ANCIENT_DEBRIS)),
    EMERALD("Emerald ore", 1, false, Blocks.EMERALD_ORE, is(Blocks.EMERALD_ORE, Blocks.DEEPSLATE_EMERALD_ORE)),
    GOLD("Gold ore", 2, false, Blocks.GOLD_ORE, is(Blocks.GOLD_ORE, Blocks.DEEPSLATE_GOLD_ORE, Blocks.NETHER_GOLD_ORE)),
    IRON("Iron ore", 8, false, Blocks.IRON_ORE, is(Blocks.IRON_ORE, Blocks.DEEPSLATE_IRON_ORE)),
    COPPER("Copper ore", 3, false, Blocks.COPPER_ORE, is(Blocks.COPPER_ORE, Blocks.DEEPSLATE_COPPER_ORE)),
    COAL("Coal ore", 8, false, Blocks.COAL_ORE, is(Blocks.COAL_ORE, Blocks.DEEPSLATE_COAL_ORE)),
    LAPIS("Lapis ore", 7, false, Blocks.LAPIS_ORE, is(Blocks.LAPIS_ORE, Blocks.DEEPSLATE_LAPIS_ORE)),
    REDSTONE("Redstone ore", 4, false, Blocks.REDSTONE_ORE, is(Blocks.REDSTONE_ORE, Blocks.DEEPSLATE_REDSTONE_ORE)),
    QUARTZ("Quartz ore", 8, false, Blocks.NETHER_QUARTZ_ORE, is(Blocks.NETHER_QUARTZ_ORE)),
    CHEST("Chest", 3, true, Blocks.CHEST, is(Blocks.CHEST)),
    TRAPPED("Trapped chest", 4, false, Blocks.TRAPPED_CHEST, is(Blocks.TRAPPED_CHEST)),
    ENDER("Ender chest", 6, false, Blocks.ENDER_CHEST, is(Blocks.ENDER_CHEST)),
    BARREL("Barrel", 2, true, Blocks.BARREL, is(Blocks.BARREL)),
    SHULKER("Shulker box", 5, true, Blocks.SHULKER_BOX, b -> b instanceof ShulkerBoxBlock),
    SPAWNER("Spawner", 5, true, Blocks.SPAWNER, is(Blocks.SPAWNER)),
    TRIAL("Trial spawner", 3, false, Blocks.TRIAL_SPAWNER, is(Blocks.TRIAL_SPAWNER)),
    VAULT("Vault", 2, false, Blocks.VAULT, is(Blocks.VAULT)),
    FURNACE("Furnaces", 8, false, Blocks.FURNACE, is(Blocks.FURNACE, Blocks.BLAST_FURNACE, Blocks.SMOKER)),
    HOPPER("Hopper", 8, false, Blocks.HOPPER, is(Blocks.HOPPER)),
    DISPENSER("Dispenser", 8, false, Blocks.DISPENSER, is(Blocks.DISPENSER, Blocks.DROPPER)),
    BEACON("Beacon", 0, false, Blocks.BEACON, is(Blocks.BEACON)),
    ENCHANT("Enchant table", 6, false, Blocks.ENCHANTING_TABLE, is(Blocks.ENCHANTING_TABLE)),
    BREWING("Brewing stand", 2, false, Blocks.BREWING_STAND, is(Blocks.BREWING_STAND)),
    PORTAL("Nether portal", 6, false, Blocks.OBSIDIAN, is(Blocks.NETHER_PORTAL)),
    END_FRAME("End portal", 1, false, Blocks.END_PORTAL_FRAME, is(Blocks.END_PORTAL_FRAME, Blocks.END_PORTAL)),
    AMETHYST("Budding amethyst", 6, false, Blocks.BUDDING_AMETHYST, is(Blocks.BUDDING_AMETHYST)),
    SUSPICIOUS("Suspicious sand", 2, false, Blocks.SUSPICIOUS_SAND, is(Blocks.SUSPICIOUS_SAND, Blocks.SUSPICIOUS_GRAVEL)),
    BEES("Bee nest", 2, false, Blocks.BEE_NEST, is(Blocks.BEE_NEST, Blocks.BEEHIVE)),
    BED("Beds", 4, false, Blocks.RED_BED, b -> b instanceof BedBlock);

    public static final String[] COLOR_NAMES = {"Cyan", "Lime", "Yellow", "Orange", "Red", "Pink", "Purple", "Blue", "White"};
    public static final int[] COLORS = {0xFF00E5FF, 0xFF39FF14, 0xFFFFE600, 0xFFFF8C00, 0xFFFF3B3B,
            0xFFFF4FD8, 0xFFA855F7, 0xFF3B82F6, 0xFFFFFFFF};

    public final String label;
    public final int defaultColor;
    public final boolean defaultOn;
    public final Block icon;
    public final Predicate<Block> match;
    public int color;
    public boolean on;

    EspBlock(String label, int color, boolean on, Block icon, Predicate<Block> match) {
        this.label = label;
        this.defaultColor = color;
        this.defaultOn = on;
        this.color = color;
        this.on = on;
        this.icon = icon;
        this.match = match;
    }

    private static Predicate<Block> is(Block... blocks) {
        return List.of(blocks)::contains;
    }
}
'''
FILES['src/main/java/com/falcon/Falcon.java'] = r'''package com.falcon;

import com.falcon.mixin.HandledScreenAccessor;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.message.v1.ClientReceiveMessageEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
import net.fabricmc.fabric.api.event.client.player.ClientPlayerBlockBreakEvents;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.block.entity.BarrelBlockEntity;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.block.entity.ChestBlockEntity;
import net.minecraft.block.entity.ShulkerBoxBlockEntity;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.DeathScreen;
import net.minecraft.client.gui.screen.GameMenuScreen;
import net.minecraft.client.gui.screen.ingame.HandledScreen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.option.CloudRenderMode;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.render.fog.FogRenderer;
import net.minecraft.client.util.InputUtil;
import net.minecraft.command.DefaultPermissions;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.ContainerComponent;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.ParticlesMode;
import net.minecraft.screen.slot.Slot;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Identifier;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.LightType;
import org.lwjgl.glfw.GLFW;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Properties;

public class Falcon implements ClientModInitializer {
    private static final Properties PROPS = new Properties();
    private static final Path FILE = FabricLoader.getInstance().getConfigDir().resolve("falcon.properties");
    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private static final ArrayDeque<Long> clicks = new ArrayDeque<>();
    static final List<BlockPos> chests = new ArrayList<>();
    private static KeyBinding menuKey, zoomKey;
    private static boolean wasAttacking;
    private boolean wasDead, gaveNightVision;
    static BlockPos death;
    static int combo;
    private int idle, ticks;
    /** How often each reaction has fired. */
    public static int hits, kills, breaks, pops, pings;

    @Override
    public void onInitializeClient() {
        load();
        menuKey = KeyBindingHelper.registerKeyBinding(new KeyBinding("Falcon menu", InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_RIGHT_SHIFT, KeyBinding.Category.MISC));
        zoomKey = KeyBindingHelper.registerKeyBinding(new KeyBinding("Falcon zoom", InputUtil.Type.KEYSYM,
                GLFW.GLFW_KEY_C, KeyBinding.Category.MISC));

        ClientLifecycleEvents.CLIENT_STARTED.register(c -> applyFog());
        ClientTickEvents.END_CLIENT_TICK.register(this::tick);

        AttackEntityCallback.EVENT.register((player, world, hand, entity, hit) -> {
            if (world.isClient() && entity instanceof LivingEntity living && living.isAlive() && !player.isSpectator()) {
                combo++;
                idle = 0;
                Effects.hit(MinecraftClient.getInstance(), living);
            }
            return ActionResult.PASS;
        });

        ClientPlayerBlockBreakEvents.AFTER.register((world, player, pos, state) -> {
            if (Module.BREAK_SOUND.on) {
                breaks++;
                Sounds.play(Sounds.Event.BREAK);
            }
        });

        ClientReceiveMessageEvents.CHAT.register((message, signed, sender, params, time) -> {
            MinecraftClient c = MinecraftClient.getInstance();
            if (sender == null || c.player == null || !sender.id().equals(c.player.getUuid())) mention(message.getString());
        });
        ClientReceiveMessageEvents.GAME.register((message, overlay) -> {
            if (!overlay) mention(message.getString());
        });

        HudElementRegistry.addLast(Identifier.of("falcon", "hud"), (ctx, counter) -> {
            AimAssist.frame(MinecraftClient.getInstance());
            trackClicks(MinecraftClient.getInstance());
            Hud.draw(ctx);
        });
        HudElementRegistry.replaceElement(VanillaHudElements.CROSSHAIR, original -> (ctx, counter) -> {
            if (!Module.CROSSHAIR.on || !MinecraftClient.getInstance().options.getPerspective().isFirstPerson()) {
                original.render(ctx, counter);
            } else {
                Hud.crosshair(ctx);
            }
        });
        HudElementRegistry.replaceElement(VanillaHudElements.SCOREBOARD, original -> (ctx, counter) -> {
            if (!Module.NO_SCOREBOARD.on) original.render(ctx, counter);
        });
        HudElementRegistry.replaceElement(VanillaHudElements.BOSS_BAR, original -> (ctx, counter) -> {
            if (!Module.NO_BOSSBAR.on) original.render(ctx, counter);
        });

        ScreenEvents.AFTER_INIT.register((client, screen, w, h) -> {
            if (screen instanceof GameMenuScreen) {
                Screens.getButtons(screen).add(ButtonWidget.builder(Text.literal("Falcon"),
                        b -> client.setScreen(new MenuScreen(screen))).dimensions(4, 4, 60, 20).build());
            }
            if (screen instanceof HandledScreen<?>) {
                ScreenEvents.afterRender(screen).register((s, ctx, mx, my, delta) -> shulker(s, ctx));
            }
        });
    }

    public static void toggle(Module m) {
        m.on = !m.on;
        MinecraftClient c = MinecraftClient.getInstance();
        switch (m) {
            case NO_CLOUDS -> {
                if (m.on) {
                    PROPS.setProperty("old.clouds", c.options.getCloudRenderMode().getValue().name());
                    c.options.getCloudRenderMode().setValue(CloudRenderMode.OFF);
                } else {
                    c.options.getCloudRenderMode().setValue(CloudRenderMode.valueOf(PROPS.getProperty("old.clouds", "FAST")));
                }
            }
            case PARTICLES -> {
                if (m.on) {
                    PROPS.setProperty("old.particles", c.options.getParticles().getValue().name());
                    c.options.getParticles().setValue(ParticlesMode.MINIMAL);
                } else {
                    c.options.getParticles().setValue(ParticlesMode.valueOf(PROPS.getProperty("old.particles", "ALL")));
                }
            }
            case ENTITY_DISTANCE -> {
                if (m.on) {
                    PROPS.setProperty("old.entity", String.valueOf(c.options.getEntityDistanceScaling().getValue()));
                    c.options.getEntityDistanceScaling().setValue(0.5);
                } else {
                    c.options.getEntityDistanceScaling().setValue(Double.parseDouble(PROPS.getProperty("old.entity", "1.0")));
                }
            }
            case NO_FOG -> applyFog();
            case TOGGLE_SPRINT -> {
                c.options.getSprintToggled().setValue(false);
                if (!m.on) c.options.sprintKey.setPressed(false);
            }
            default -> { }
        }
        Hud.activeList = null;
        save();
    }

    private static void mention(String text) {
        MinecraftClient c = MinecraftClient.getInstance();
        if (Module.MENTION_PING.on && c.player != null
                && text.toLowerCase().contains(c.getSession().getUsername().toLowerCase())) {
            pings++;
            Sounds.raw("block.note_block.pling", 1.6f);
        }
    }

    /** Moves a module with choices to its next one. */
    public static void cycle(Module m) {
        m.value = (m.value + 1) % m.choices.length;
        Ui.theme(Module.THEME.value);
        save();
    }

    static boolean zoomHeld() {
        return zoomKey != null && zoomKey.isPressed();
    }

    /** Checked every frame so quick clicks are not missed. */
    static void trackClicks(MinecraftClient c) {
        long now = System.currentTimeMillis();
        boolean attacking = c.options.attackKey.isPressed();
        if (attacking && !wasAttacking) clicks.add(now);
        wasAttacking = attacking;
        while (!clicks.isEmpty() && now - clicks.peek() > 1000) clicks.poll();
    }

    static int clicksPerSecond() {
        return clicks.size();
    }

    private static void applyFog() {
        boolean fog = FogRenderer.toggleFog();
        if (fog == Module.NO_FOG.on) FogRenderer.toggleFog();
    }

    private static void load() {
        if (Files.exists(FILE)) {
            try (InputStream in = Files.newInputStream(FILE)) {
                PROPS.load(in);
            } catch (IOException e) {
                e.printStackTrace();
            }
        }
        for (Module m : Module.values()) {
            m.on = Boolean.parseBoolean(PROPS.getProperty(m.name(), String.valueOf(m.onByDefault())));
            m.key = Integer.parseInt(PROPS.getProperty("bind." + m.name(), "-1"));
            if (m.choices.length > 0) {
                int value = Integer.parseInt(PROPS.getProperty("value." + m.name(), "0"));
                m.value = Math.floorMod(value, m.choices.length);
            }
        }
        Ui.theme(Module.THEME.value);
        for (Sounds.Event e : Sounds.Event.values()) {
            int choice = Integer.parseInt(PROPS.getProperty("sound." + e.name(), String.valueOf(e.fallback)));
            e.choice = Math.floorMod(choice, Sounds.LIST.length);
        }
        Sounds.volume = Integer.parseInt(PROPS.getProperty("sound.volume", "75"));
        for (EspBlock b : EspBlock.values()) {
            b.on = Boolean.parseBoolean(PROPS.getProperty("esp." + b.name(), String.valueOf(b.defaultOn)));
            int color = Integer.parseInt(PROPS.getProperty("color." + b.name(), String.valueOf(b.defaultColor)));
            b.color = Math.floorMod(color, EspBlock.COLORS.length);
        }
    }

    static void save() {
        for (Module m : Module.values()) {
            PROPS.setProperty(m.name(), String.valueOf(m.on));
            PROPS.setProperty("bind." + m.name(), String.valueOf(m.key));
            PROPS.setProperty("value." + m.name(), String.valueOf(m.value));
        }
        for (Sounds.Event e : Sounds.Event.values()) PROPS.setProperty("sound." + e.name(), String.valueOf(e.choice));
        PROPS.setProperty("sound.volume", String.valueOf(Sounds.volume));
        for (EspBlock b : EspBlock.values()) {
            PROPS.setProperty("esp." + b.name(), String.valueOf(b.on));
            PROPS.setProperty("color." + b.name(), String.valueOf(b.color));
        }
        try (OutputStream out = Files.newOutputStream(FILE)) {
            PROPS.store(out, "Falcon Client");
        } catch (IOException e) {
            e.printStackTrace();
        }
    }

    private void tick(MinecraftClient c) {
        while (menuKey.wasPressed()) c.setScreen(new MenuScreen(c.currentScreen));

        Effects.music(c);

        if (c.player == null || c.world == null) {
            chests.clear();
            Effects.leftWorld();
            return;
        }
        ticks++;
        Effects.tick(c, ticks);
        for (Module m : Module.values()) {
            boolean down = m.key >= 0 && c.currentScreen == null && InputUtil.isKeyPressed(c.getWindow(), m.key);
            if (down && !m.held) {
                toggle(m);
                Ui.click(m.on ? 1.4f : 0.7f);
            }
            m.held = down;
        }
        if (Module.TOGGLE_SPRINT.on) c.options.sprintKey.setPressed(true);

        if (Module.FULLBRIGHT.on && !c.player.hasStatusEffect(StatusEffects.NIGHT_VISION)) {
            c.player.addStatusEffect(new StatusEffectInstance(StatusEffects.NIGHT_VISION, -1, 0, false, false, false));
            gaveNightVision = true;
        } else if (!Module.FULLBRIGHT.on && gaveNightVision) {
            c.player.removeStatusEffect(StatusEffects.NIGHT_VISION);
            gaveNightVision = false;
        }

        if (++idle > 60 || c.player.hurtTime > 0) combo = 0;

        boolean dead = c.currentScreen instanceof DeathScreen;
        if (dead && !wasDead) death = c.player.getBlockPos();
        wasDead = dead;

        if (ticks % 20 == 0) {
            chests.clear();
            if (Module.CHEST_FINDER.on && espAllowed(c)) findChests(c);
        }

        Esp.tick(c);
    }

    private void findChests(MinecraftClient c) {
        int px = c.player.getChunkPos().x, pz = c.player.getChunkPos().z;
        for (int x = px - 3; x <= px + 3; x++) {
            for (int z = pz - 3; z <= pz + 3; z++) {
                for (BlockEntity be : c.world.getChunk(x, z).getBlockEntities().values()) {
                    if (be instanceof ChestBlockEntity || be instanceof BarrelBlockEntity || be instanceof ShulkerBoxBlockEntity) {
                        chests.add(be.getPos());
                    }
                }
            }
        }
        BlockPos me = c.player.getBlockPos();
        chests.sort(Comparator.comparingDouble(p -> p.getSquaredDistance(me)));
    }

    /** ESP works in singleplayer, or on a server where you are an operator (your own server). */
    static boolean espAllowed(MinecraftClient c) {
        return c.player != null && (c.isInSingleplayer()
                || c.player.getPermissions().hasPermission(DefaultPermissions.GAMEMASTERS));
    }

    private static void shulker(Object screen, DrawContext ctx) {
        if (!Module.SHULKER.on) return;
        Slot slot = ((HandledScreenAccessor) screen).falcon$getFocusedSlot();
        if (slot == null) return;
        ContainerComponent box = slot.getStack().get(DataComponentTypes.CONTAINER);
        if (box == null) return;
        MinecraftClient c = MinecraftClient.getInstance();
        int i = 0;
        for (ItemStack s : box.iterateNonEmpty()) {
            int x = 4 + (i % 9) * 18, y = 4 + (i / 9) * 18;
            ctx.fill(x, y, x + 17, y + 17, 0xE0202020);
            ctx.drawItem(s, x, y);
            ctx.drawStackOverlay(c.textRenderer, s, x, y);
            i++;
        }
    }
}
'''
