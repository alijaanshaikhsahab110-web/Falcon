# Writes the Falcon Client project files and draws its two images. Run: python3 falcon_project.py
import os
from PIL import Image, ImageDraw

FILES = {}
FILES['build.gradle'] = r'''plugins { id 'fabric-loom' version '1.14-SNAPSHOT' }
version = '1.5.0'
group = 'com.falcon'
base { archivesName = 'falcon-client' }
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
        ctx.fill(l - 1, t - 1, l + 325, t + 215, Ui.ACCENT);
        ctx.fill(l, t, l + 324, t + 214, Ui.PANEL);
        ctx.fill(l, t, l + 324, t + 2, Ui.ACCENT);
        ctx.drawCenteredTextWithShadow(textRenderer, "BLOCK ESP  " + (page + 1) + "/" + pages(), width / 2, t + 7, Ui.TEXT);

        EspBlock[] all = EspBlock.values();
        for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < all.length; i++) {
            EspBlock b = all[page * PER_PAGE + i];
            int x = l + 4 + (i % 2) * 160, y = t + 20 + (i / 2) * 20;
            ctx.fill(x, y, x + 156, y + 18, Ui.in(mx, my, x, y, 156, 18) ? Ui.HOVER : Ui.ROW);
            if (b.on) ctx.fill(x, y, x + 2, y + 18, EspBlock.COLORS[b.color]);
            ctx.drawItem(new ItemStack(b.icon), x + 4, y + 1);
            ctx.drawTextWithShadow(textRenderer, b.label, x + 23, y + 5, b.on ? Ui.TEXT : Ui.MUTED);
            ctx.fill(x + 120, y + 3, x + 132, y + 15, Ui.TEXT);
            ctx.fill(x + 121, y + 4, x + 131, y + 14, EspBlock.COLORS[b.color]);
            Ui.toggle(ctx, x + 136, y + 5, b.on);
        }
        ctx.drawCenteredTextWithShadow(textRenderer, "Tap the colour square to change colour", width / 2, t + 182, Ui.MUTED);
        Ui.button(ctx, l + 4, t + 193, 80, 17, "< Prev", false, mx, my);
        Ui.button(ctx, width / 2 - 40, t + 193, 80, 17, "Back", false, mx, my);
        Ui.button(ctx, l + 240, t + 193, 80, 17, "Next >", false, mx, my);
    }

    @Override
    public boolean mouseClicked(Click click, boolean doubled) {
        double mx = click.x(), my = click.y();
        int l = left(), t = top();
        EspBlock[] all = EspBlock.values();
        for (int i = 0; i < PER_PAGE && page * PER_PAGE + i < all.length; i++) {
            EspBlock b = all[page * PER_PAGE + i];
            int x = l + 4 + (i % 2) * 160, y = t + 20 + (i / 2) * 20;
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
        if (Ui.in(mx, my, l + 4, t + 193, 80, 17)) {
            page = (page + pages() - 1) % pages();
        } else if (Ui.in(mx, my, l + 240, t + 193, 80, 17)) {
            page = (page + 1) % pages();
        } else if (Ui.in(mx, my, width / 2 - 40, t + 193, 80, 17)) {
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

    private Esp() {}

    /** Forget scan results, for example after the block selection changes. */
    public static void reset() {
        TYPES.clear();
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
        if (TYPES.isEmpty()) {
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
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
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

    private final ArrayDeque<Long> clicks = new ArrayDeque<>();
    private final List<BlockPos> chests = new ArrayList<>();
    private KeyBinding menuKey, zoomKey;
    private boolean wasAttacking, wasDead, gaveNightVision;
    private Integer fovBeforeZoom;
    private BlockPos death;
    private int combo, idle, ticks;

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
            if (world.isClient() && entity instanceof LivingEntity) {
                combo++;
                idle = 0;
            }
            return ActionResult.PASS;
        });

        HudElementRegistry.addLast(Identifier.of("falcon", "hud"), (ctx, counter) -> hud(ctx));
        HudElementRegistry.replaceElement(VanillaHudElements.CROSSHAIR, original -> (ctx, counter) -> {
            MinecraftClient c = MinecraftClient.getInstance();
            if (!Module.CROSSHAIR.on || !c.options.getPerspective().isFirstPerson()) {
                original.render(ctx, counter);
                return;
            }
            int x = ctx.getScaledWindowWidth() / 2, y = ctx.getScaledWindowHeight() / 2;
            ctx.fill(x - 5, y, x - 1, y + 1, 0xFF00FF88);
            ctx.fill(x + 2, y, x + 6, y + 1, 0xFF00FF88);
            ctx.fill(x, y - 5, x + 1, y - 1, 0xFF00FF88);
            ctx.fill(x, y + 2, x + 1, y + 6, 0xFF00FF88);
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
        save();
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
            m.on = Boolean.parseBoolean(PROPS.getProperty(m.name(), String.valueOf(m == Module.MODULE_LIST)));
            m.key = Integer.parseInt(PROPS.getProperty("bind." + m.name(), "-1"));
        }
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
        }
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

        boolean zoom = Module.ZOOM.on && zoomKey.isPressed();
        if (zoom && fovBeforeZoom == null) {
            fovBeforeZoom = c.options.getFov().getValue();
            c.options.getFov().setValue(30);
        } else if (!zoom && fovBeforeZoom != null) {
            c.options.getFov().setValue(fovBeforeZoom);
            fovBeforeZoom = null;
        }

        if (c.player == null || c.world == null) return;
        ticks++;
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

    private void hud(DrawContext ctx) {
        MinecraftClient c = MinecraftClient.getInstance();
        if (c.player == null || c.world == null || c.options.hudHidden) return;
        List<String> lines = new ArrayList<>();
        BlockPos pos = c.player.getBlockPos();
        int w = ctx.getScaledWindowWidth(), h = ctx.getScaledWindowHeight();

        long now = System.currentTimeMillis();
        boolean attacking = c.options.attackKey.isPressed();
        if (attacking && !wasAttacking) clicks.add(now);
        wasAttacking = attacking;
        while (!clicks.isEmpty() && now - clicks.peek() > 1000) clicks.poll();

        if (Module.FPS.on) lines.add("FPS: " + c.getCurrentFps());
        if (Module.PING.on && c.getNetworkHandler() != null) {
            var entry = c.getNetworkHandler().getPlayerListEntry(c.player.getUuid());
            if (entry != null) lines.add("Ping: " + entry.getLatency() + " ms");
        }
        if (Module.CPS.on) lines.add("CPS: " + clicks.size());
        if (Module.COMBO.on && combo > 0) lines.add("Combo: " + combo);
        if (Module.LIGHT.on) lines.add("Block light: " + c.world.getLightLevel(LightType.BLOCK, pos));
        if (Module.SATURATION.on) lines.add(String.format("Saturation: %.1f", c.player.getHungerManager().getSaturationLevel()));
        if (Module.TOTEMS.on) {
            int n = 0;
            for (int i = 0; i < c.player.getInventory().size(); i++) {
                ItemStack s = c.player.getInventory().getStack(i);
                if (s.isOf(Items.TOTEM_OF_UNDYING)) n += s.getCount();
            }
            lines.add("Totems: " + n);
        }
        if (Module.BLOCK_INFO.on && c.crosshairTarget instanceof BlockHitResult hit && hit.getType() == HitResult.Type.BLOCK) {
            lines.add("Block: " + c.world.getBlockState(hit.getBlockPos()).getBlock().getName().getString());
        }
        if (Module.POTIONS.on) {
            for (StatusEffectInstance e : c.player.getStatusEffects()) {
                if (e.isInfinite()) continue;
                int sec = e.getDuration() / 20;
                lines.add(String.format("%s %d %d:%02d", e.getEffectType().value().getName().getString(),
                        e.getAmplifier() + 1, sec / 60, sec % 60));
            }
        }
        if (Module.DEATH_COORDS.on && death != null) lines.add("Died at " + death.toShortString());
        if (Module.CHEST_FINDER.on && espAllowed(c)) {
            for (BlockPos p : chests.subList(0, Math.min(5, chests.size()))) {
                lines.add("Chest " + p.toShortString() + " (" + (int) Math.sqrt(p.getSquaredDistance(pos)) + "m)");
            }
        }

        watermark(ctx, c, w);
        if (Module.MODULE_LIST.on) moduleList(ctx, c, w, h);

        int y = 28;
        for (String s : lines) {
            ctx.fill(2, y - 2, 10 + c.textRenderer.getWidth(s), y + 9, 0x90000000);
            ctx.fill(2, y - 2, 4, y + 9, Ui.ACCENT);
            ctx.drawTextWithShadow(c.textRenderer, s, 7, y, 0xFFFFFFFF);
            y += 11;
        }

        if (Module.ARMOR.on) {
            int ay = h - 90;
            for (EquipmentSlot slot : ARMOR) {
                ItemStack s = c.player.getEquippedStack(slot);
                if (!s.isEmpty()) {
                    ctx.drawItem(s, w - 20, ay);
                    if (s.isDamageable()) {
                        String left = String.valueOf(s.getMaxDamage() - s.getDamage());
                        ctx.drawTextWithShadow(c.textRenderer, left, w - 24 - c.textRenderer.getWidth(left), ay + 5, 0xFFFFFFFF);
                    }
                }
                ay += 17;
            }
        }

        if (Module.DURABILITY.on) {
            boolean low = low(c.player.getMainHandStack()) || low(c.player.getOffHandStack());
            for (EquipmentSlot slot : ARMOR) low |= low(c.player.getEquippedStack(slot));
            if (low) ctx.drawCenteredTextWithShadow(c.textRenderer, "LOW DURABILITY!", w / 2, h / 2 - 30, 0xFFFF5555);
        }

        if (Module.COOLDOWN.on) {
            float p = c.player.getAttackCooldownProgress(0.0f);
            if (p < 1.0f) {
                ctx.fill(w / 2 - 10, h / 2 + 10, w / 2 + 10, h / 2 + 12, 0x80000000);
                ctx.fill(w / 2 - 10, h / 2 + 10, w / 2 - 10 + (int) (20 * p), h / 2 + 12, 0xFFFFFFFF);
            }
        }

        if (Module.KEYSTROKES.on) {
            key(ctx, "W", w - 40, 36, c.options.forwardKey);
            key(ctx, "A", w - 58, 54, c.options.leftKey);
            key(ctx, "S", w - 40, 54, c.options.backKey);
            key(ctx, "D", w - 22, 54, c.options.rightKey);
            key(ctx, "L", w - 58, 72, c.options.attackKey);
            key(ctx, "_", w - 40, 72, c.options.jumpKey);
            key(ctx, "R", w - 22, 72, c.options.useKey);
        }
    }

    /** ESP works in singleplayer, or on a server where you are an operator (your own server). */
    static boolean espAllowed(MinecraftClient c) {
        return c.player != null && (c.isInSingleplayer()
                || c.player.getPermissions().hasPermission(DefaultPermissions.GAMEMASTERS));
    }

    /** Active modules down the right side, longest name first. */
    private static void moduleList(DrawContext ctx, MinecraftClient c, int w, int h) {
        int y = Module.KEYSTROKES.on ? 92 : 36;
        List<Module> active = new ArrayList<>();
        for (Module m : Module.values()) if (m.on && m != Module.MODULE_LIST) active.add(m);
        active.sort(Comparator.comparingInt((Module m) -> c.textRenderer.getWidth(m.label)).reversed());
        for (Module m : active) {
            if (y > h - 105) break;
            int x = w - c.textRenderer.getWidth(m.label) - 8;
            ctx.fill(x - 3, y - 1, w, y + 9, 0x90000000);
            ctx.fill(w - 2, y - 1, w, y + 9, Ui.ACCENT);
            ctx.drawTextWithShadow(c.textRenderer, m.label, x, y, Ui.ACCENT);
            y += 10;
        }
    }

    private static void watermark(DrawContext ctx, MinecraftClient c, int w) {
        String name = "\u00a7lFALCON";
        int x = w - c.textRenderer.getWidth(name) - 16;
        ctx.fill(x, 18, w - 4, 32, 0xE6000000);
        ctx.fill(x, 18, x + 2, 32, Ui.ACCENT);
        ctx.fill(x, 31, w - 4, 32, Ui.ACCENT);
        ctx.drawTextWithShadow(c.textRenderer, name, x + 7, 21, Ui.ACCENT);
    }

    private static boolean low(ItemStack s) {
        return s.isDamageable() && s.getMaxDamage() - s.getDamage() < s.getMaxDamage() / 10;
    }

    private static void key(DrawContext ctx, String label, int x, int y, KeyBinding k) {
        ctx.fill(x, y, x + 16, y + 16, k.isPressed() ? 0xC0FFFFFF : 0x80000000);
        ctx.drawCenteredTextWithShadow(MinecraftClient.getInstance().textRenderer, label, x + 8, y + 4,
                k.isPressed() ? 0xFF000000 : 0xFFFFFFFF);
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
FILES['src/main/java/com/falcon/MenuScreen.java'] = r'''package com.falcon;

import net.minecraft.client.gui.Click;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.input.KeyInput;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

import java.util.Arrays;
import java.util.List;

/** Click GUI: one column per category. */
public class MenuScreen extends Screen {
    private static final String[] TABS = {"PvP", "HUD", "Boost", "ESP"};
    private static final int ROW_H = 14;
    private final Screen parent;
    private boolean bindMode;
    private Module binding;

    public MenuScreen(Screen parent) {
        super(Text.literal("Falcon Client"));
        this.parent = parent;
    }

    private int colW() {
        return Math.min(110, (width - 20) / 4);
    }

    private int colX(int col) {
        return (width - (colW() * 4 + 12)) / 2 + col * (colW() + 4);
    }

    private int top() {
        return Math.max(20, height / 2 - 100);
    }

    private static List<Module> column(int col) {
        return Arrays.stream(Module.values()).filter(m -> m.tab == col).toList();
    }

    static String keyName(int key) {
        return InputUtil.Type.KEYSYM.createFromCode(key).getLocalizedText().getString();
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) {
        ctx.fillGradient(0, 0, width, height, 0xB0000000, 0xC0240508);
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        super.render(ctx, mx, my, delta);
        int w = colW(), t = top();
        ctx.drawCenteredTextWithShadow(textRenderer, "\u00a7lFALCON\u00a7r \u00a77v1.5", width / 2, t - 13, Ui.ACCENT);

        for (int col = 0; col < TABS.length; col++) {
            int x = colX(col);
            List<Module> list = column(col);
            ctx.fill(x, t, x + w, t + 16 + list.size() * ROW_H, Ui.PANEL);
            ctx.fill(x, t + 14, x + w, t + 16, Ui.ACCENT);
            ctx.drawCenteredTextWithShadow(textRenderer, TABS[col], x + w / 2, t + 3, Ui.TEXT);
            for (int i = 0; i < list.size(); i++) {
                Module m = list.get(i);
                int y = t + 16 + i * ROW_H;
                boolean hover = Ui.in(mx, my, x, y, w, ROW_H);
                if (m.on) ctx.fill(x, y, x + w, y + ROW_H - 1, 0xFF8E1620);
                else if (hover) ctx.fill(x, y, x + w, y + ROW_H - 1, Ui.HOVER);
                ctx.drawTextWithShadow(textRenderer, m.label, x + 4, y + 3, m.on ? Ui.TEXT : Ui.MUTED);
                String tag = m == binding ? "?" : m == Module.BLOCK_ESP ? "..." : m.key >= 0 ? keyName(m.key) : "";
                if (tag.length() > 5) tag = tag.substring(0, 5);
                ctx.drawTextWithShadow(textRenderer, tag, x + w - 4 - textRenderer.getWidth(tag), y + 3, Ui.MUTED);
            }
        }

        if (!Falcon.espAllowed(client)) {
            ctx.drawTextWithShadow(textRenderer, "ESP off: need op", colX(3), t + 16 + column(3).size() * ROW_H + 4, Ui.ACCENT);
        }
        if (binding != null) {
            ctx.drawCenteredTextWithShadow(textRenderer, "Press a key for " + binding.label + " (Esc clears)",
                    width / 2, t + 178, Ui.TEXT);
        }
        Ui.button(ctx, width / 2 - 84, t + 190, 80, 16, "Bind keys", bindMode, mx, my);
        Ui.button(ctx, width / 2 + 4, t + 190, 80, 16, "Done", false, mx, my);
    }

    @Override
    public boolean mouseClicked(Click click, boolean doubled) {
        double mx = click.x(), my = click.y();
        int w = colW(), t = top();
        for (int col = 0; col < TABS.length; col++) {
            List<Module> list = column(col);
            for (int i = 0; i < list.size(); i++) {
                Module m = list.get(i);
                int x = colX(col), y = t + 16 + i * ROW_H;
                if (!Ui.in(mx, my, x, y, w, ROW_H)) continue;
                if (m == Module.BLOCK_ESP && !bindMode && (click.button() == 1 || Ui.in(mx, my, x + w - 20, y, 20, ROW_H))) {
                    Ui.click(1.0f);
                    client.setScreen(new BlockEspScreen(this));
                } else if (bindMode || click.button() == 1) {
                    binding = m;
                    Ui.click(1.2f);
                } else {
                    Falcon.toggle(m);
                    Ui.click(m.on ? 1.4f : 0.7f);
                }
                return true;
            }
        }
        if (Ui.in(mx, my, width / 2 - 84, t + 190, 80, 16)) {
            bindMode = !bindMode;
            binding = null;
            Ui.click(1.0f);
            return true;
        }
        if (Ui.in(mx, my, width / 2 + 4, t + 190, 80, 16)) {
            Ui.click(1.0f);
            close();
            return true;
        }
        return super.mouseClicked(click, doubled);
    }

    @Override
    public boolean keyPressed(KeyInput input) {
        if (binding == null) return super.keyPressed(input);
        int key = input.key();
        binding.key = key == GLFW.GLFW_KEY_ESCAPE || key == GLFW.GLFW_KEY_BACKSPACE ? -1 : key;
        binding.held = true;
        binding = null;
        bindMode = false;
        Falcon.save();
        return true;
    }

    @Override
    public void close() {
        client.setScreen(parent);
    }
}
'''
FILES['src/main/java/com/falcon/Module.java'] = r'''package com.falcon;

public enum Module {
    FPS("FPS", 1), PING("Ping", 1), CHEST_FINDER("Chest finder", 3),
    ARMOR("Armor status", 0), POTIONS("Potion timers", 0), CPS("CPS", 0),
    KEYSTROKES("Keystrokes", 0), COMBO("Combo counter", 0), COOLDOWN("Cooldown bar", 0),
    CROSSHAIR("Crosshair", 0), LOW_FIRE("Low fire", 0), LOW_SHIELD("Low shield", 0),
    TOGGLE_SPRINT("Toggle sprint", 0), ZOOM("Zoom (hold C)", 0), FULLBRIGHT("Fullbright", 2),
    PARTICLES("Less particles", 2), NO_FOG("No fog", 2), NO_CLOUDS("No clouds", 2),
    ENTITY_DISTANCE("Entity limit", 2), DEATH_COORDS("Death coords", 1), DURABILITY("Durability alert", 1),
    LIGHT("Light level", 1), SATURATION("Saturation", 1), TOTEMS("Totem counter", 0),
    SHULKER("Shulker preview", 1), BLOCK_INFO("Block info", 1), MODULE_LIST("Module list", 1),
    BLOCK_ESP("Block ESP", 3), ENTITY_HIGHLIGHT("Entity ESP", 3);

    public final String label;
    public final int tab;
    public boolean on;
    public int key = -1;
    boolean held;

    Module(String label, int tab) {
        this.label = label;
        this.tab = tab;
    }
}
'''
FILES['src/main/java/com/falcon/Ui.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvents;

/** Shared look of the Falcon screens. */
final class Ui {
    static final int PANEL = 0xF50B0B0F, ROW = 0xFF17171D, HOVER = 0xFF24242D, ACCENT = 0xFFE11D2E,
            TEXT = 0xFFFFFFFF, MUTED = 0xFF8B8B96, OFF = 0xFF3A3A44;

    private Ui() {}

    static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    static void button(DrawContext ctx, int x, int y, int w, int h, String label, boolean active, int mx, int my) {
        ctx.fill(x, y, x + w, y + h, active ? ACCENT : in(mx, my, x, y, w, h) ? HOVER : ROW);
        ctx.drawCenteredTextWithShadow(MinecraftClient.getInstance().textRenderer, label, x + w / 2, y + (h - 8) / 2, TEXT);
    }

    static void toggle(DrawContext ctx, int x, int y, boolean on) {
        ctx.fill(x, y, x + 18, y + 9, on ? ACCENT : OFF);
        int knob = on ? x + 10 : x + 1;
        ctx.fill(knob, y + 1, knob + 7, y + 8, TEXT);
    }

    /** Higher pitch when something turns on, lower when it turns off. */
    static void click(float pitch) {
        MinecraftClient.getInstance().getSoundManager()
                .play(PositionedSoundInstance.ui(SoundEvents.UI_BUTTON_CLICK, pitch));
    }
}
'''
FILES['src/main/java/com/falcon/mixin/FireMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.client.gui.hud.InGameOverlayRenderer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.texture.Sprite;
import net.minecraft.client.util.math.MatrixStack;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(InGameOverlayRenderer.class)
public class FireMixin {
    @Inject(method = "renderFireOverlay", at = @At("HEAD"))
    private static void falcon$push(MatrixStack m, VertexConsumerProvider v, Sprite s, CallbackInfo ci) {
        m.push();
        if (Module.LOW_FIRE.on) m.translate(0.0f, -0.3f, 0.0f);
    }

    @Inject(method = "renderFireOverlay", at = @At("RETURN"))
    private static void falcon$pop(MatrixStack m, VertexConsumerProvider v, Sprite s, CallbackInfo ci) {
        m.pop();
    }
}
'''
FILES['src/main/java/com/falcon/mixin/HandledScreenAccessor.java'] = r'''package com.falcon.mixin;

import net.minecraft.client.gui.screen.ingame.HandledScreen;
import net.minecraft.screen.slot.Slot;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(HandledScreen.class)
public interface HandledScreenAccessor {
    @Accessor("focusedSlot")
    Slot falcon$getFocusedSlot();
}
'''
FILES['src/main/java/com/falcon/mixin/ShieldMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.item.HeldItemRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.util.Hand;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(HeldItemRenderer.class)
public class ShieldMixin {
    @Inject(method = "renderFirstPersonItem", at = @At("HEAD"))
    private void falcon$push(AbstractClientPlayerEntity p, float tick, float pitch, Hand hand, float swing,
            ItemStack item, float equip, MatrixStack m, OrderedRenderCommandQueue q, int light, CallbackInfo ci) {
        m.push();
        if (Module.LOW_SHIELD.on && item.isOf(Items.SHIELD)) m.translate(0.0f, -0.2f, 0.0f);
    }

    @Inject(method = "renderFirstPersonItem", at = @At("RETURN"))
    private void falcon$pop(AbstractClientPlayerEntity p, float tick, float pitch, Hand hand, float swing,
            ItemStack item, float equip, MatrixStack m, OrderedRenderCommandQueue q, int light, CallbackInfo ci) {
        m.pop();
    }
}
'''
FILES['src/main/resources/fabric.mod.json'] = r'''{
  "schemaVersion": 1,
  "id": "falcon",
  "version": "1.5.0",
  "name": "Falcon Client",
  "icon": "assets/falcon/icon.png",
  "environment": "client",
  "entrypoints": { "client": ["com.falcon.Falcon"] },
  "mixins": ["falcon.mixins.json"],
  "depends": { "fabricloader": ">=0.18.0", "minecraft": "1.21.11", "fabric-api": ">=0.141.3" },
  "suggests": { "sodium": "*", "sodium-extra": "*" }
}
'''
FILES['src/main/resources/falcon.mixins.json'] = r'''{
  "required": true,
  "package": "com.falcon.mixin",
  "compatibilityLevel": "JAVA_21",
  "client": ["FireMixin", "ShieldMixin", "HandledScreenAccessor"],
  "injectors": { "defaultRequire": 1 }
}
'''
for path, text in FILES.items():
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

# original falcon head art
N=512
im=Image.new('RGBA',(N,N))
d=ImageDraw.Draw(im)
d.ellipse((8,8,504,504),fill=(12,12,16),outline=(225,29,46),width=16)
d.polygon([(96,470),(120,260),(170,140),(270,100),(350,140),(385,210),(370,300),(400,470),(256,500)],fill=(78,96,128))
d.polygon([(250,270),(350,240),(372,310),(400,468),(256,498),(185,430),(215,330)],fill=(240,232,214))
d.polygon([(262,215),(330,230),(318,300),(285,380),(255,300)],fill=(30,36,54))
d.polygon([(190,160),(270,112),(350,150),(380,205),(290,185)],fill=(38,48,72))
d.polygon([(355,190),(410,205),(448,250),(440,318),(418,275),(358,268)],fill=(255,196,45))
d.polygon([(415,230),(448,250),(440,318),(418,275)],fill=(40,40,48))
d.ellipse((268,182,338,252),fill=(255,196,45))
d.ellipse((282,196,326,240),fill=(12,12,16))
d.ellipse((308,204,320,216),fill=(255,255,255))
os.makedirs('src/main/resources/assets/falcon/textures/gui')
icon=im.resize((128,128),Image.LANCZOS); icon.save('src/main/resources/assets/falcon/icon.png')
ban=Image.new('RGBA',(324,18)); b=ImageDraw.Draw(ban)
for x in range(324):
    k=x/323
    b.line([(x,0),(x,17)],fill=(int(12+(150-12)*k),int(12+(14-12)*k),int(16+(24-16)*k),255))
small=im.resize((18,18),Image.LANCZOS)
ban.alpha_composite(small,(2,0)); ban.alpha_composite(small.transpose(Image.FLIP_LEFT_RIGHT),(304,0))
ban.save('src/main/resources/assets/falcon/textures/gui/banner.png')


# On GitHub, build here so that a failed build leaves its log in the repo.
if os.environ.get('GITHUB_ACTIONS'):
    import subprocess, sys
    run = subprocess.run(['gradle', 'build'], capture_output=True, text=True)
    print(run.stdout + run.stderr)
    if run.returncode:
        open('build.log', 'w').write((run.stdout + run.stderr)[-40000:])
        for args in (['config', 'user.name', 'github-actions'],
                     ['config', 'user.email', 'github-actions@users.noreply.github.com'],
                     ['add', '-f', 'build.log'], ['commit', '-m', 'build log'], ['push']):
            subprocess.run(['git'] + args)
        sys.exit(1)
