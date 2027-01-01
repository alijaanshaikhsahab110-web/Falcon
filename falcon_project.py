# Writes the Falcon Client project files and draws its two images. Run: python3 falcon_project.py
import os
from PIL import Image, ImageDraw

FILES = {}
FILES['build.gradle'] = r'''plugins { id 'fabric-loom' version '1.14-SNAPSHOT' }
version = '1.1.0'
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
import net.minecraft.client.render.DrawStyle;
import net.minecraft.client.render.fog.FogRenderer;
import net.minecraft.client.util.InputUtil;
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
import net.minecraft.world.debug.gizmo.GizmoDrawing;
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
        for (Module m : Module.values()) m.on = Boolean.parseBoolean(PROPS.getProperty(m.name(), "false"));
    }

    private static void save() {
        for (Module m : Module.values()) PROPS.setProperty(m.name(), String.valueOf(m.on));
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
            if ((Module.CHEST_FINDER.on || Module.CHEST_HIGHLIGHT.on) && c.isInSingleplayer()) findChests(c);
        }

        if (Module.CHEST_HIGHLIGHT.on && c.isInSingleplayer()) {
            try (var scope = c.newGizmoScope()) {
                for (BlockPos p : chests) {
                    GizmoDrawing.box(p, DrawStyle.stroked(0xFFFFAA00, 3.0f)).ignoreOcclusion();
                }
            }
        }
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
        if (Module.CHEST_FINDER.on && c.isInSingleplayer()) {
            for (BlockPos p : chests.subList(0, Math.min(5, chests.size()))) {
                lines.add("Chest " + p.toShortString() + " (" + (int) Math.sqrt(p.getSquaredDistance(pos)) + "m)");
            }
        }

        int y = 28;
        for (String s : lines) {
            ctx.drawTextWithShadow(c.textRenderer, s, 4, y, 0xFFFFFFFF);
            y += 10;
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
            key(ctx, "W", w - 40, 4, c.options.forwardKey);
            key(ctx, "A", w - 58, 22, c.options.leftKey);
            key(ctx, "S", w - 40, 22, c.options.backKey);
            key(ctx, "D", w - 22, 22, c.options.rightKey);
            key(ctx, "L", w - 58, 40, c.options.attackKey);
            key(ctx, "_", w - 40, 40, c.options.jumpKey);
            key(ctx, "R", w - 22, 40, c.options.useKey);
        }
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

import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

public class MenuScreen extends Screen {
    private static final Identifier BANNER = Identifier.of("falcon", "textures/gui/banner.png");
    private final Screen parent;

    public MenuScreen(Screen parent) {
        super(Text.literal("Falcon Client"));
        this.parent = parent;
    }

    @Override
    protected void init() {
        int i = 0;
        for (Module m : Module.values()) {
            int x = width / 2 - 154 + (i % 3) * 104;
            int y = 24 + (i / 3) * 20;
            addDrawableChild(ButtonWidget.builder(name(m), b -> {
                Falcon.toggle(m);
                b.setMessage(name(m));
            }).dimensions(x, y, 100, 18).build());
            i++;
        }
        addDrawableChild(ButtonWidget.builder(Text.literal("Done"), b -> close())
                .dimensions(width / 2 + 54, 24 + ((i - 1) / 3) * 20, 100, 18).build());
    }

    private static Text name(Module m) {
        return Text.literal((m.on ? "\u00a7a" : "\u00a77") + m.label);
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) {
        ctx.fillGradient(0, 0, width, height, 0xD0140A2E, 0xE0041C2C);
        int l = width / 2 - 162, r = width / 2 + 162, t = 4, b = 230;
        ctx.fill(l, t, r, b, 0xB0101018);
        ctx.drawTexture(RenderPipelines.GUI_TEXTURED, BANNER, l, t, 0.0f, 0.0f, 324, 18, 324, 18);
        ctx.fill(l, b - 2, r, b, 0xFF1FB6C9);
        ctx.fill(l, t + 18, l + 1, b - 2, 0xFF6A3DF0);
        ctx.fill(r - 1, t + 18, r, b - 2, 0xFF6A3DF0);
    }

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        super.render(ctx, mouseX, mouseY, delta);
        ctx.drawCenteredTextWithShadow(textRenderer, title, width / 2, 10, 0xFFFFFFFF);
    }

    @Override
    public void close() {
        client.setScreen(parent);
    }
}
'''
FILES['src/main/java/com/falcon/Module.java'] = r'''package com.falcon;

public enum Module {
    FPS("FPS"), PING("Ping"), CHEST_FINDER("Chest finder (SP)"),
    ARMOR("Armor status"), POTIONS("Potion timers"), CPS("CPS"),
    KEYSTROKES("Keystrokes"), COMBO("Combo counter"), COOLDOWN("Cooldown bar"),
    CROSSHAIR("Crosshair"), LOW_FIRE("Low fire"), LOW_SHIELD("Low shield"),
    TOGGLE_SPRINT("Toggle sprint"), ZOOM("Zoom (hold C)"), FULLBRIGHT("Fullbright"),
    PARTICLES("Less particles"), NO_FOG("No fog"), NO_CLOUDS("No clouds"),
    ENTITY_DISTANCE("Entity limit"), DEATH_COORDS("Death coords"), DURABILITY("Durability alert"),
    LIGHT("Light level"), SATURATION("Saturation"), TOTEMS("Totem counter"),
    SHULKER("Shulker preview"), BLOCK_INFO("Block info"),
    CHEST_HIGHLIGHT("Chest glow (SP)"), ENTITY_HIGHLIGHT("Entity glow (SP)");

    public final String label;
    public boolean on;

    Module(String label) {
        this.label = label;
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
  "version": "1.1.0",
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
  "client": ["FireMixin", "ShieldMixin", "HandledScreenAccessor", "OutlineMixin"],
  "injectors": { "defaultRequire": 1 }
}
'''
FILES['src/main/java/com/falcon/mixin/OutlineMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(MinecraftClient.class)
public class OutlineMixin {
    @Inject(method = "hasOutline", at = @At("HEAD"), cancellable = true)
    private void falcon$outline(Entity entity, CallbackInfoReturnable<Boolean> cir) {
        MinecraftClient c = (MinecraftClient) (Object) this;
        if (Module.ENTITY_HIGHLIGHT.on && c.isInSingleplayer() && entity != c.player
                && (entity instanceof LivingEntity || entity instanceof ItemEntity)) {
            cir.setReturnValue(true);
        }
    }
}
'''
for path, text in FILES.items():
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

# original falcon head art
N=512
im=Image.new('RGBA',(N,N))
d=ImageDraw.Draw(im)
d.ellipse((8,8,504,504),fill=(20,28,52),outline=(31,182,201),width=16)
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
    b.line([(x,0),(x,17)],fill=(int(106+(31-106)*k),int(61+(182-61)*k),int(240+(201-240)*k),255))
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
