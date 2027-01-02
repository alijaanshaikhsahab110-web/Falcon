FILES['src/main/java/com/falcon/Hud.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.EntityHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.LightType;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Everything drawn over the game. */
final class Hud {
    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
    private static final int[][] CROSS = {{0x00FF88, 0}, {0xFFFFFF, 0}, {0x00FF88, 1}, {0xFFFFFF, 1},
            {0x00E5FF, 2}, {0xFFE600, 3}, {0xFF4FD8, 4}, {0xFF3B3B, 5}};
    static List<Module> activeList;

    private Hud() {}

    static void crosshair(DrawContext ctx) {
        int x = ctx.getScaledWindowWidth() / 2, y = ctx.getScaledWindowHeight() / 2;
        int color = 0xFF000000 | CROSS[Module.CROSSHAIR.value][0];
        switch (CROSS[Module.CROSSHAIR.value][1]) {
            case 0 -> {
                ctx.fill(x - 5, y, x - 1, y + 1, color);
                ctx.fill(x + 2, y, x + 6, y + 1, color);
                ctx.fill(x, y - 5, x + 1, y - 1, color);
                ctx.fill(x, y + 2, x + 1, y + 6, color);
            }
            case 1 -> ctx.fill(x - 1, y - 1, x + 2, y + 2, color);
            case 2 -> {
                for (int a = 0; a < 360; a += 15) {
                    int px = x + (int) Math.round(Math.cos(Math.toRadians(a)) * 4);
                    int py = y + (int) Math.round(Math.sin(Math.toRadians(a)) * 4);
                    ctx.fill(px, py, px + 1, py + 1, color);
                }
            }
            case 3 -> {
                ctx.fill(x - 5, y, x + 6, y + 1, color);
                ctx.fill(x, y + 1, x + 1, y + 6, color);
            }
            case 4 -> {
                for (int i = 2; i < 6; i++) {
                    for (int dx = -1; dx <= 1; dx += 2) {
                        ctx.fill(x + dx * i, y - i, x + dx * i + 1, y - i + 1, color);
                        ctx.fill(x + dx * i, y + i, x + dx * i + 1, y + i + 1, color);
                    }
                }
            }
            default -> {
                ctx.fill(x - 3, y - 3, x + 4, y - 2, color);
                ctx.fill(x - 3, y + 3, x + 4, y + 4, color);
                ctx.fill(x - 3, y - 2, x - 2, y + 3, color);
                ctx.fill(x + 3, y - 2, x + 4, y + 3, color);
            }
        }
    }

    private static int count(MinecraftClient c, Item item) {
        int n = 0;
        for (int i = 0; i < c.player.getInventory().size(); i++) {
            ItemStack s = c.player.getInventory().getStack(i);
            if (s.isOf(item)) n += s.getCount();
        }
        return n;
    }

    static void draw(DrawContext ctx) {
        MinecraftClient c = MinecraftClient.getInstance();
        if (c.player == null || c.world == null || c.options.hudHidden) return;
        int w = ctx.getScaledWindowWidth(), h = ctx.getScaledWindowHeight();
        long now = System.currentTimeMillis();
        info(ctx, c, w, h);
        watermark(ctx, c, w);
        if (Module.MODULE_LIST.on) moduleList(ctx, c, w, h);
        target(ctx, c, w, h);

        if (Module.HIT_MARKER.on && now - Effects.hitAt < 180) {
            for (int i = 3; i < 7; i++) {
                for (int dx = -1; dx <= 1; dx += 2) {
                    for (int dy = -1; dy <= 1; dy += 2) {
                        ctx.fill(w / 2 + dx * i, h / 2 + dy * i, w / 2 + dx * i + 1, h / 2 + dy * i + 1, 0xFFFFFFFF);
                    }
                }
            }
        }
        if (Module.DAMAGE_NUMBERS.on && now - Effects.damageAt < 800) {
            int rise = (int) ((now - Effects.damageAt) / 50);
            ctx.drawTextWithShadow(c.textRenderer, String.format("-%.1f", Effects.damage), w / 2 + 12, h / 2 - 6 - rise, 0xFFFF5555);
        }
        if (Module.DAMAGE_DIRECTION.on && c.player.hurtTime > 0) {
            double angle = Math.toRadians(c.player.getDamageTiltYaw() - 90.0f);
            for (int r = 30; r < 37; r++) {
                for (int spread = -12; spread <= 12; spread += 3) {
                    double a = angle + Math.toRadians(spread);
                    int x = w / 2 + (int) (Math.sin(a) * r), y = h / 2 - (int) (Math.cos(a) * r);
                    ctx.fill(x - 1, y - 1, x + 1, y + 1, 0xC0FF2222);
                }
            }
        }
        if (Module.TOTEM_POP.on && now - Effects.popAt < 2500) {
            ctx.drawCenteredTextWithShadow(c.textRenderer, Effects.popped + " popped a totem!", w / 2, 40, 0xFFFFD700);
        }
        int warn = h / 2 - 30;
        if (Module.DURABILITY.on) {
            boolean low = low(c.player.getMainHandStack()) || low(c.player.getOffHandStack());
            for (EquipmentSlot slot : ARMOR) low |= low(c.player.getEquippedStack(slot));
            if (low) {
                ctx.drawCenteredTextWithShadow(c.textRenderer, "LOW DURABILITY!", w / 2, warn, 0xFFFF5555);
                warn -= 11;
            }
        }
        if (Module.INVENTORY_FULL.on && c.player.getInventory().getEmptySlot() == -1) {
            ctx.drawCenteredTextWithShadow(c.textRenderer, "INVENTORY FULL", w / 2, warn, 0xFFFFAA00);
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

    private static void info(DrawContext ctx, MinecraftClient c, int w, int h) {
        List<String> lines = new ArrayList<>();
        BlockPos pos = c.player.getBlockPos();
        if (Module.FPS.on) lines.add("FPS: " + c.getCurrentFps());
        if (Module.PING.on && c.getNetworkHandler() != null) {
            var entry = c.getNetworkHandler().getPlayerListEntry(c.player.getUuid());
            if (entry != null) lines.add("Ping: " + entry.getLatency() + " ms");
        }
        if (Module.TPS.on) lines.add(Effects.tps < 0 ? "TPS: ..." : String.format("TPS: %.1f", Effects.tps));
        if (Module.CPS.on) lines.add("CPS: " + Falcon.clicksPerSecond());
        if (Module.COMBO.on && Falcon.combo > 0) lines.add("Combo: " + Falcon.combo);
        if (Module.HIT_DISTANCE.on && Effects.distance >= 0) lines.add(String.format("Hit: %.2f blocks", Effects.distance));
        if (Module.TOTEMS.on) lines.add("Totems: " + count(c, Items.TOTEM_OF_UNDYING));
        if (Module.GAPPLES.on) lines.add("Gapples: " + (count(c, Items.GOLDEN_APPLE) + count(c, Items.ENCHANTED_GOLDEN_APPLE)));
        if (Module.PEARLS.on) lines.add("Pearls: " + count(c, Items.ENDER_PEARL));
        if (Module.PEARL_COOLDOWN.on) {
            float left = c.player.getItemCooldownManager().getCooldownProgress(new ItemStack(Items.ENDER_PEARL), 0.0f);
            lines.add(left > 0 ? "Pearl: " + (int) Math.ceil(left * 100) + "%" : "Pearl: ready");
        }
        if (Module.BIOME.on) {
            lines.add("Biome: " + c.world.getBiome(pos).getKey()
                    .map(k -> k.getValue().getPath().replace('_', ' ')).orElse("unknown"));
        }
        if (Module.LIGHT.on) lines.add("Block light: " + c.world.getLightLevel(LightType.BLOCK, pos));
        if (Module.SATURATION.on) lines.add(String.format("Saturation: %.1f", c.player.getHungerManager().getSaturationLevel()));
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
        if (Module.DEATH_COORDS.on && Falcon.death != null) lines.add("Died at " + Falcon.death.toShortString());
        if (Module.CHEST_FINDER.on && Falcon.espAllowed(c)) {
            for (BlockPos p : Falcon.chests.subList(0, Math.min(3, Falcon.chests.size()))) {
                lines.add("Chest " + p.toShortString() + " (" + (int) Math.sqrt(p.getSquaredDistance(pos)) + "m)");
            }
        }
        int fit = Math.max(1, (h - 70) / 11);
        if (lines.size() > fit) lines = lines.subList(0, fit);
        if (lines.isEmpty()) return;
        int wide = 0;
        for (String s : lines) wide = Math.max(wide, c.textRenderer.getWidth(s));
        Ui.round(ctx, 3, 26, wide + 14, lines.size() * 11 + 6, 0xA00C0D12);
        ctx.fill(3, 30, 5, 28 + lines.size() * 11, Ui.ACCENT);
        int y = 30;
        for (String s : lines) {
            ctx.drawTextWithShadow(c.textRenderer, s, 10, y, 0xFFFFFFFF);
            y += 11;
        }
    }

    private static void target(DrawContext ctx, MinecraftClient c, int w, int h) {
        if (!Module.TARGET_HEALTH.on && !Module.TARGET_ARMOR.on) return;
        LivingEntity t = Effects.target;
        if (c.crosshairTarget instanceof EntityHitResult hit && hit.getEntity() instanceof LivingEntity seen) t = seen;
        if (t == null || !t.isAlive() || t.isInvisible()) return;
        boolean gear = false;
        if (Module.TARGET_ARMOR.on) {
            gear = !t.getMainHandStack().isEmpty();
            for (EquipmentSlot slot : ARMOR) gear |= !t.getEquippedStack(slot).isEmpty();
        }
        if (!gear && !Module.TARGET_HEALTH.on) return;
        int x = w / 2 + 24, y = h / 2 + 16;
        Ui.round(ctx, x, y, 104, (Module.TARGET_HEALTH.on ? 28 : 16) + (gear ? 18 : 0), 0xC00C0D12);
        ctx.drawTextWithShadow(c.textRenderer, c.textRenderer.trimToWidth(t.getName().getString(), 96), x + 4, y + 4, 0xFFFFFFFF);
        if (Module.TARGET_HEALTH.on) {
            float part = Math.max(0, Math.min(1, t.getHealth() / t.getMaxHealth()));
            ctx.fill(x + 4, y + 17, x + 70, y + 23, 0xFF333642);
            ctx.fill(x + 4, y + 17, x + 4 + (int) (66 * part), y + 23, part > 0.5f ? 0xFF39D353 : part > 0.25f ? 0xFFFFB020 : 0xFFFF3B3B);
            ctx.drawTextWithShadow(c.textRenderer, String.format("%.1f", t.getHealth()), x + 74, y + 16, 0xFFFFFFFF);
        }
        if (gear) {
            int row = y + (Module.TARGET_HEALTH.on ? 27 : 14);
            for (int i = 0; i < ARMOR.length; i++) ctx.drawItem(t.getEquippedStack(ARMOR[i]), x + 4 + i * 18, row);
            ctx.drawItem(t.getMainHandStack(), x + 82, row);
        }
    }

    /** Active modules down the right side, longest name first. */
    private static void moduleList(DrawContext ctx, MinecraftClient c, int w, int h) {
        int y = Module.KEYSTROKES.on ? 92 : 36;
        if (activeList == null) {
            activeList = new ArrayList<>();
            for (Module m : Module.values()) {
                if (m.on && m != Module.MODULE_LIST && m != Module.THEME) activeList.add(m);
            }
            activeList.sort(Comparator.comparingInt((Module m) -> c.textRenderer.getWidth(m.label)).reversed());
        }
        int room = Math.max(1, (h - 93 - y) / 10);
        int shown = activeList.size() > room ? room - 1 : activeList.size();
        for (Module m : activeList.subList(0, shown)) {
            int x = w - c.textRenderer.getWidth(m.label) - 8;
            ctx.fill(x - 3, y - 1, w, y + 9, 0x90000000);
            ctx.fill(w - 2, y - 1, w, y + 9, Ui.ACCENT);
            ctx.drawTextWithShadow(c.textRenderer, m.label, x, y, Ui.ACCENT);
            y += 10;
        }
        if (shown < activeList.size()) {
            String more = "+" + (activeList.size() - shown) + " more";
            ctx.drawTextWithShadow(c.textRenderer, more, w - c.textRenderer.getWidth(more) - 8, y, Ui.MUTED);
        }
    }

    private static void watermark(DrawContext ctx, MinecraftClient c, int w) {
        String name = "\u00a7lFALCON";
        int x = w - c.textRenderer.getWidth(name) - 30;
        Ui.round(ctx, x, 18, w - 4 - x, 15, 0xE60C0D12);
        ctx.fill(x + 3, 32, w - 7, 33, Ui.ACCENT);
        Ui.logo(ctx, x + 5, 19, 12);
        ctx.drawTextWithShadow(c.textRenderer, name, x + 20, 21, Ui.ACCENT);
    }

    private static boolean low(ItemStack s) {
        return s.isDamageable() && s.getMaxDamage() - s.getDamage() < s.getMaxDamage() / 10;
    }

    private static void key(DrawContext ctx, String label, int x, int y, KeyBinding k) {
        Ui.round(ctx, x, y, 16, 16, k.isPressed() ? Ui.ACCENT : 0x900C0D12);
        ctx.drawCenteredTextWithShadow(MinecraftClient.getInstance().textRenderer, label, x + 8, y + 4, 0xFFFFFFFF);
    }
}
'''
FILES['src/main/java/com/falcon/MenuScreen.java'] = r'''package com.falcon;

import net.minecraft.client.gui.Click;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.input.KeyInput;
import net.minecraft.client.util.InputUtil;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.text.Text;
import net.minecraft.util.Util;
import org.lwjgl.glfw.GLFW;

import java.util.Arrays;
import java.util.List;

/** Main menu: categories on the left, module cards on the right. */
public class MenuScreen extends Screen {
    private static final String[] TABS = {"PvP", "HUD", "Visual", "Boost", "Assist", "Sound"};
    private static final List<List<Module>> TABLE = table();
    private static final float[] SWITCH = new float[Module.values().length];
    private static final int H = 222, SIDE = 88;
    private static int tab;
    private static final int[] PAGE = new int[TABS.length];
    private static final int PER_PAGE = 12;
    private final Screen parent;
    private final long opened = Util.getMeasuringTimeMs();
    private boolean bindMode;
    private Module binding;

    public MenuScreen(Screen parent) {
        super(Text.literal("Falcon Client"));
        this.parent = parent;
        for (Module m : Module.values()) SWITCH[m.ordinal()] = m.on ? 1.0f : 0.0f;
    }

    private static List<List<Module>> table() {
        return java.util.stream.IntStream.range(0, TABS.length)
                .mapToObj(t -> Arrays.stream(Module.values()).filter(m -> m.tab == t).toList()).toList();
    }

    private int w() {
        return Math.min(420, width - 6);
    }

    private int left() {
        return (width - w()) / 2;
    }

    private int top() {
        return Math.max(2, (height - H) / 2);
    }

    private int cardW() {
        return (w() - SIDE - 16) / 2;
    }

    private int cardX(int i) {
        return left() + SIDE + 6 + (i % 2) * (cardW() + 4);
    }

    private int cardY(int i) {
        return top() + 33 + (i / 2) * 31;
    }

    private static ItemStack tabIcon(int index) {
        return new ItemStack(switch (index) {
            case 0 -> Items.IRON_SWORD;
            case 1 -> Items.COMPASS;
            case 2 -> Items.PAINTING;
            case 3 -> Items.FEATHER;
            case 4 -> Items.ENDER_EYE;
            default -> Items.NOTE_BLOCK;
        });
    }

    private static ItemStack icon(Module m) {
        return new ItemStack(switch (m) {
            case ARMOR -> Items.DIAMOND_CHESTPLATE;
            case POTIONS -> Items.POTION;
            case CPS -> Items.STONE_BUTTON;
            case KEYSTROKES -> Items.COMPARATOR;
            case COMBO -> Items.BLAZE_POWDER;
            case COOLDOWN -> Items.CLOCK;
            case CROSSHAIR -> Items.TARGET;
            case LOW_FIRE -> Items.FLINT_AND_STEEL;
            case LOW_SHIELD -> Items.SHIELD;
            case TOGGLE_SPRINT -> Items.LEATHER_BOOTS;
            case ZOOM -> Items.SPYGLASS;
            case TOTEMS -> Items.TOTEM_OF_UNDYING;
            case FPS -> Items.REDSTONE;
            case PING -> Items.REPEATER;
            case DEATH_COORDS -> Items.SKELETON_SKULL;
            case DURABILITY -> Items.ANVIL;
            case LIGHT -> Items.TORCH;
            case SATURATION -> Items.COOKED_BEEF;
            case SHULKER -> Items.SHULKER_BOX;
            case BLOCK_INFO -> Items.BOOK;
            case MODULE_LIST -> Items.PAPER;
            case FULLBRIGHT -> Items.GLOWSTONE;
            case PARTICLES -> Items.FIREWORK_STAR;
            case NO_FOG -> Items.GLASS;
            case NO_CLOUDS -> Items.WHITE_WOOL;
            case ENTITY_DISTANCE -> Items.ARMOR_STAND;
            case CHEST_FINDER -> Items.CHEST;
            case BLOCK_ESP -> Items.DIAMOND_ORE;
            case ENTITY_HIGHLIGHT -> Items.ENDER_EYE;
            case AIM_ASSIST -> Items.BOW;
            case HIT_SOUND -> Items.IRON_SWORD;
            case KILL_SOUND -> Items.DIAMOND_SWORD;
            case BREAK_SOUND -> Items.DIAMOND_PICKAXE;
            case MINE_SOUND -> Items.IRON_PICKAXE;
            case HIT_MARKER -> Items.ARROW;
            case TARGET_HEALTH -> Items.APPLE;
            case TARGET_ARMOR -> Items.IRON_CHESTPLATE;
            case DAMAGE_NUMBERS -> Items.NAME_TAG;
            case HIT_DISTANCE -> Items.STICK;
            case GAPPLES -> Items.GOLDEN_APPLE;
            case PEARLS -> Items.ENDER_PEARL;
            case PEARL_COOLDOWN -> Items.CLOCK;
            case INVENTORY_FULL -> Items.BUNDLE;
            case BIOME -> Items.GRASS_BLOCK;
            case TPS -> Items.OBSERVER;
            case HIT_PARTICLES -> Items.NETHER_STAR;
            case KILL_EFFECT -> Items.FIREWORK_ROCKET;
            case TOTEM_POP -> Items.TOTEM_OF_UNDYING;
            case DAMAGE_DIRECTION -> Items.RECOVERY_COMPASS;
            case NO_HURT_SHAKE -> Items.FEATHER;
            case NO_PUMPKIN -> Items.CARVED_PUMPKIN;
            case CLEAR_WATER -> Items.WATER_BUCKET;
            case NO_SCOREBOARD -> Items.OAK_SIGN;
            case NO_BOSSBAR -> Items.WITHER_SKELETON_SKULL;
            case NO_VIGNETTE -> Items.GLASS_PANE;
            case NO_PORTAL -> Items.OBSIDIAN;
            case NO_WEATHER -> Items.SUNFLOWER;
            case BLOCK_OUTLINE -> Items.ITEM_FRAME;
            case HIT_COLOR -> Items.RED_DYE;
            case MENTION_PING -> Items.BELL;
            case THEME -> Items.MAGENTA_DYE;
            case SMOOTH_ZOOM -> Items.ENDER_EYE;
            case BACKGROUND_FPS -> Items.REDSTONE_TORCH;
            case MENU_MUSIC -> Items.JUKEBOX;
        });
    }

    /** Opens the module's category and returns a point on its card, in GUI coordinates. */
    public int[] rowCenter(Module m) {
        tab = m.tab;
        int i = TABLE.get(tab).indexOf(m);
        PAGE[tab] = i / PER_PAGE;
        i %= PER_PAGE;
        return new int[] {cardX(i) + cardW() / 3, cardY(i) + 14};
    }

    /** A point on a category button, in GUI coordinates. */
    public int[] tabCenter(int index) {
        return new int[] {left() + SIDE / 2, top() + 32 + index * 21 + 9};
    }

    private static Sounds.Event soundOf(Module m) {
        return switch (m) {
            case HIT_SOUND -> Sounds.Event.HIT;
            case KILL_SOUND -> Sounds.Event.KILL;
            case BREAK_SOUND -> Sounds.Event.BREAK;
            case MINE_SOUND -> Sounds.Event.MINE;
            default -> null;
        };
    }

    private static boolean hasOptions(Module m) {
        return m == Module.BLOCK_ESP || soundOf(m) != null || m.choices.length > 0;
    }

    private int pages() {
        return Math.max(1, (TABLE.get(tab).size() + PER_PAGE - 1) / PER_PAGE);
    }

    private List<Module> shown() {
        List<Module> all = TABLE.get(tab);
        return all.subList(PAGE[tab] * PER_PAGE, Math.min(all.size(), (PAGE[tab] + 1) * PER_PAGE));
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) {
        ctx.fillGradient(0, 0, width, height, 0xA0000000, 0xC0120406);
    }

    @Override
    public void render(DrawContext ctx, int mx, int my, float delta) {
        super.render(ctx, mx, my, delta);
        long age = Util.getMeasuringTimeMs() - opened;
        int l = left(), t = top() + (age >= 150 ? 0 : (int) ((150 - age) / 18)), drop = t - top();
        long on = Arrays.stream(Module.values()).filter(m -> m.on).count();
        String status = on + " active";
        if (binding != null) status = "Press a key (Esc clears)";
        else if (bindMode) status = "Tap a module to bind";
        else if (tab == 4 && !Falcon.espAllowed(client)) status = "Assist needs op here";
        Ui.window(ctx, l, t, w(), H, "CLIENT", status);

        ctx.fill(l, t + 27, l + SIDE, t + H - 2, Ui.SIDE);
        for (int i = 0; i < TABS.length; i++) {
            int y = t + 32 + i * 21;
            boolean selected = i == tab;
            if (selected || Ui.in(mx, my, l + 4, y, SIDE - 8, 19)) {
                Ui.round(ctx, l + 4, y, SIDE - 8, 19, selected ? Ui.ACTIVE : Ui.HOVER);
            }
            if (selected) ctx.fill(l + 4, y + 3, l + 6, y + 17, Ui.ACCENT);
            ctx.drawItem(tabIcon(i), l + 9, y + 2);
            ctx.drawTextWithShadow(textRenderer, TABS[i], l + 29, y + 6, selected ? Ui.TEXT : Ui.MUTED);
            String count = String.valueOf(TABLE.get(i).stream().filter(m -> m.on).count());
            ctx.drawTextWithShadow(textRenderer, count, l + SIDE - 10 - textRenderer.getWidth(count), y + 6,
                    selected ? Ui.ACCENT : Ui.OFF);
        }
        if (pages() > 1) {
            Ui.button(ctx, l + 6, t + 160, 18, 13, "<", false, mx, my);
            ctx.drawCenteredTextWithShadow(textRenderer, (PAGE[tab] + 1) + "/" + pages(), l + SIDE / 2, t + 163, Ui.MUTED);
            Ui.button(ctx, l + SIDE - 24, t + 160, 18, 13, ">", false, mx, my);
        }
        Ui.button(ctx, l + 6, t + H - 46, SIDE - 12, 18, "Bind keys", bindMode, mx, my);
        Ui.button(ctx, l + 6, t + H - 24, SIDE - 12, 18, "Done", false, mx, my);

        List<Module> list = shown();
        for (int i = 0; i < list.size(); i++) {
            Module m = list.get(i);
            int x = cardX(i), y = cardY(i) + drop, w = cardW();
            boolean hover = Ui.in(mx, my, x, y, w, 28);
            if (hover) Ui.round(ctx, x - 1, y - 1, w + 2, 30, Ui.ACCENT);
            Ui.round(ctx, x, y, w, 28, hover ? Ui.HOVER : m.on ? Ui.ACTIVE : Ui.ROW);
            if (m.on) ctx.fill(x, y + 4, x + 2, y + 24, Ui.ACCENT);
            String name = m.label + (m.key >= 0 ? " \u00a78[" + keyName(m.key) + "]" : "");
            ctx.drawItem(icon(m), x + 5, y + 6);
            int room = w - 54;
            ctx.drawTextWithShadow(textRenderer, textRenderer.trimToWidth(name, room), x + 25, y + 5, Ui.TEXT);
            ctx.drawTextWithShadow(textRenderer, textRenderer.trimToWidth(m.description(), w - (hasOptions(m) ? 51 : 28)),
                    x + 25, y + 17, Ui.MUTED);
            float target = m.on ? 1.0f : 0.0f;
            SWITCH[m.ordinal()] += (target - SWITCH[m.ordinal()]) * 0.25f;
            if (m != Module.THEME) Ui.toggle(ctx, x + w - 26, y + 4, SWITCH[m.ordinal()]);
            if (hasOptions(m)) Ui.button(ctx, x + w - 24, y + 16, 18, 10, "\u00b7\u00b7\u00b7", false, mx, my);
        }
    }

    static String keyName(int key) {
        return InputUtil.Type.KEYSYM.createFromCode(key).getLocalizedText().getString();
    }

    @Override
    public boolean mouseClicked(Click click, boolean doubled) {
        double mx = click.x(), my = click.y();
        int l = left(), t = top();
        for (int i = 0; i < TABS.length; i++) {
            if (Ui.in(mx, my, l + 4, t + 32 + i * 21, SIDE - 8, 19)) {
                tab = i;
                binding = null;
                Ui.click(1.0f);
                return true;
            }
        }
        List<Module> list = shown();
        for (int i = 0; i < list.size(); i++) {
            Module m = list.get(i);
            int x = cardX(i), y = cardY(i), w = cardW();
            if (!Ui.in(mx, my, x, y, w, 28)) continue;
            boolean options = hasOptions(m) && (click.button() == 1 || Ui.in(mx, my, x + w - 28, y + 14, 28, 14));
            if ((options || m == Module.THEME) && !bindMode) {
                Ui.click(1.0f);
                if (m.choices.length > 0) Falcon.cycle(m);
                else client.setScreen(m == Module.BLOCK_ESP ? new BlockEspScreen(this) : new SoundScreen(this, soundOf(m)));
            } else if (bindMode || click.button() == 1) {
                binding = m;
                Ui.click(1.2f);
            } else {
                Falcon.toggle(m);
                Ui.click(m.on ? 1.4f : 0.7f);
            }
            return true;
        }
        if (pages() > 1 && (Ui.in(mx, my, l + 6, t + 160, 18, 13) || Ui.in(mx, my, l + SIDE - 24, t + 160, 18, 13))) {
            PAGE[tab] = (PAGE[tab] + (mx < l + SIDE / 2.0 ? pages() - 1 : 1)) % pages();
            Ui.click(1.0f);
            return true;
        }
        if (Ui.in(mx, my, l + 6, t + H - 46, SIDE - 12, 18)) {
            bindMode = !bindMode;
            binding = null;
            Ui.click(1.0f);
            return true;
        }
        if (Ui.in(mx, my, l + 6, t + H - 24, SIDE - 12, 18)) {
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
    ARMOR("Armor", 0, "Armor and durability"), POTIONS("Potions", 0, "Potion timers"),
    CPS("CPS", 0, "Clicks per second"), KEYSTROKES("Keystrokes", 0, "Shows keys you press"),
    COMBO("Combo", 0, "Hits in a row"), COOLDOWN("Cooldown", 0, "Attack cooldown bar"),
    TOGGLE_SPRINT("Toggle sprint", 0, "Always sprint"), TOTEMS("Totems", 0, "Totem counter"),
    GAPPLES("Golden apples", 0, "Apple counter"), PEARLS("Ender pearls", 0, "Pearl counter"),
    PEARL_COOLDOWN("Pearl cooldown", 0, "Time until next throw"), TARGET_HEALTH("Target health", 0, "Health of your target"),
    TARGET_ARMOR("Target armor", 0, "Gear of your target"), HIT_DISTANCE("Hit distance", 0, "Range of your last hit"),
    TOTEM_POP("Totem pop alert", 0, "Who popped a totem"), ZOOM("Zoom (C)", 0, "Hold C to zoom"),
    SMOOTH_ZOOM("Smooth zoom", 0, "Glides in and out"),

    FPS("FPS", 1, "Frames per second"), PING("Ping", 1, "Server delay"), TPS("Server TPS", 1, "Server speed"),
    BIOME("Biome name", 1, "Where you are"), DEATH_COORDS("Death coords", 1, "Where you last died"),
    DURABILITY("Durability", 1, "Gear break warning"), INVENTORY_FULL("Inventory full", 1, "No free slot warning"),
    LIGHT("Light level", 1, "Light where you stand"), SATURATION("Saturation", 1, "Hidden food value"),
    SHULKER("Shulkers", 1, "Peek inside shulkers"), BLOCK_INFO("Block info", 1, "Block you aim at"),
    MENTION_PING("Mention ping", 1, "Sound on your name"), MODULE_LIST("Module list", 1, "Active module list"),

    THEME("Theme colour", 2, "", "Red", "Blue", "Green", "Purple", "Orange", "Pink", "Cyan"),
    CROSSHAIR("Crosshair", 2, "", "Green cross", "White cross", "Green dot", "White dot", "Cyan circle",
            "Yellow T", "Pink X", "Red square"),
    LOW_FIRE("Low fire", 2, "Less fire on screen"), LOW_SHIELD("Low shield", 2, "Shield sits lower"),
    DAMAGE_NUMBERS("Damage numbers", 2, "Damage you deal"), DAMAGE_DIRECTION("Damage direction", 2, "Where hits come from"),
    HIT_PARTICLES("Hit particles", 2, "", "Crit", "Sharpness", "Hearts", "Flame", "Sparks"),
    KILL_EFFECT("Kill effect", 2, "", "Totem burst", "Firework", "Souls", "Hearts", "Sparkles"),
    HIT_COLOR("Hit colour", 2, "", "Red", "Cyan", "Lime", "Yellow", "Pink", "Purple", "White"),
    BLOCK_OUTLINE("Block outline", 2, "", "Red", "Cyan", "Lime", "Yellow", "Pink", "Purple", "White"),
    NO_HURT_SHAKE("No hurt shake", 2, "Steady when hit"), NO_PUMPKIN("No pumpkin blur", 2, "Clear pumpkin view"),
    CLEAR_WATER("Clear water", 2, "No water overlay"), NO_VIGNETTE("No vignette", 2, "No dark corners"),
    NO_PORTAL("No portal overlay", 2, "Clear in portals"), NO_SCOREBOARD("No scoreboard", 2, "Hides the sidebar"),
    NO_BOSSBAR("No boss bar", 2, "Hides boss bars"), NO_WEATHER("Weather off", 2, "No rain or snow"),

    FULLBRIGHT("Fullbright", 3, "See in the dark"), PARTICLES("Particles", 3, "Fewer particles"),
    NO_FOG("No fog", 3, "Turns fog off"), NO_CLOUDS("No clouds", 3, "Turns clouds off"),
    ENTITY_DISTANCE("Entity limit", 3, "Fewer far mobs"), BACKGROUND_FPS("Background FPS", 3, "10 FPS when hidden"),

    CHEST_FINDER("Chest finder", 4, "Nearest chests"), BLOCK_ESP("Block ESP", 4, "Boxes on blocks"),
    ENTITY_HIGHLIGHT("Entity ESP", 4, "Boxes on entities"), AIM_ASSIST("Aim assist", 4, "Mobs only"),

    HIT_SOUND("Hit sound", 5, "Plays on hit"), KILL_SOUND("Kill sound", 5, "Plays on kill"),
    BREAK_SOUND("Break sound", 5, "Plays on break"), MINE_SOUND("Mining sound", 5, "Ticks when mining"),
    HIT_MARKER("Hit marker", 5, "Flash on hit"),
    MENU_MUSIC("Menu music", 5, "", "Pigstep", "Cat", "Otherside", "Chirp", "Mall");

    public final String label;
    private final String description;
    public final String[] choices;
    public final int tab;
    public boolean on;
    public int value;
    public int key = -1;
    boolean held;

    Module(String label, int tab, String description, String... choices) {
        this.label = label;
        this.tab = tab;
        this.description = description;
        this.choices = choices;
    }

    String description() {
        return choices.length > 0 ? choices[value] : description;
    }

    boolean onByDefault() {
        return this == MODULE_LIST || this == HIT_SOUND || this == KILL_SOUND || this == BREAK_SOUND || this == HIT_MARKER;
    }
}
'''
FILES['src/main/java/com/falcon/SoundScreen.java'] = r'''package com.falcon;

import net.minecraft.client.gui.Click;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.text.Text;

/** Tap a sound to hear it and use it. */
public class SoundScreen extends Screen {
    private final Screen parent;
    private Sounds.Event event;

    public SoundScreen(Screen parent, Sounds.Event event) {
        super(Text.literal("Falcon sounds"));
        this.parent = parent;
        this.event = event;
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
        Ui.window(ctx, l, t - 7, 324, 223, "SOUNDS", "Tap to hear");
        Sounds.Event[] events = Sounds.Event.values();
        for (int i = 0; i < events.length; i++) {
            Ui.button(ctx, l + 4 + i * 80, t + 24, 76, 16, events[i].label, events[i] == event, mx, my);
        }
        for (int i = 0; i < Sounds.LIST.length; i++) {
            Ui.button(ctx, l + 4 + (i % 3) * 106, t + 44 + (i / 3) * 16, 104, 15, Sounds.LIST[i][0],
                    i == event.choice, mx, my);
        }
        Ui.button(ctx, l + 4, t + 192, 104, 17, "Volume " + Sounds.volume + "%", false, mx, my);
        Ui.button(ctx, l + 216, t + 192, 104, 17, "Back", false, mx, my);
    }

    @Override
    public boolean mouseClicked(Click click, boolean doubled) {
        double mx = click.x(), my = click.y();
        int l = left(), t = top();
        Sounds.Event[] events = Sounds.Event.values();
        for (int i = 0; i < events.length; i++) {
            if (Ui.in(mx, my, l + 4 + i * 80, t + 24, 76, 16)) {
                event = events[i];
                Ui.click(1.0f);
                return true;
            }
        }
        for (int i = 0; i < Sounds.LIST.length; i++) {
            if (Ui.in(mx, my, l + 4 + (i % 3) * 106, t + 44 + (i / 3) * 16, 104, 15)) {
                event.choice = i;
                Sounds.play(event);
                Falcon.save();
                return true;
            }
        }
        if (Ui.in(mx, my, l + 4, t + 192, 104, 17)) {
            Sounds.volume = Sounds.volume % 100 + 25;
            Sounds.play(event);
            Falcon.save();
            return true;
        }
        if (Ui.in(mx, my, l + 216, t + 192, 104, 17)) {
            Ui.click(1.0f);
            close();
            return true;
        }
        return super.mouseClicked(click, doubled);
    }

    @Override
    public void close() {
        client.setScreen(parent);
    }
}
'''
FILES['src/main/java/com/falcon/Sounds.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;

/** The sounds you can pick, and which one each event uses. */
public final class Sounds {
    public static final String[][] LIST = {
        {"Ding", "entity.experience_orb.pickup"}, {"Arrow ding", "entity.arrow.hit_player"},
        {"Pling", "block.note_block.pling"}, {"Bell", "block.note_block.bell"},
        {"8-bit", "block.note_block.bit"}, {"Chime", "block.note_block.chime"},
        {"Cowbell", "block.note_block.cow_bell"}, {"Xylophone", "block.note_block.xylophone"},
        {"Tick", "block.note_block.hat"}, {"Crystal", "block.amethyst_block.chime"},
        {"Crystal hit", "block.amethyst_block.hit"}, {"Anvil", "block.anvil.land"},
        {"Crit", "entity.player.attack.crit"}, {"Sweep", "entity.player.attack.sweep"},
        {"Glass", "block.glass.break"}, {"Pop", "entity.item.pickup"},
        {"Bamboo", "block.bamboo.break"}, {"Egg", "entity.chicken.egg"},
        {"Firework", "entity.firework_rocket.blast"}, {"Big bell", "block.bell.use"},
        {"Trident", "item.trident.hit"}, {"Level up", "entity.player.levelup"},
        {"Meow", "entity.cat.ambient"}, {"Villager", "entity.villager.yes"},
        {"Custom 1", "falcon:custom1"}, {"Custom 2", "falcon:custom2"}, {"Custom 3", "falcon:custom3"}
    };

    public enum Event {
        HIT("Hit", 1), KILL("Kill", 21), BREAK("Break", 15), MINE("Mining", 8);

        public final String label;
        public final int fallback;
        public int choice;

        Event(String label, int fallback) {
            this.label = label;
            this.fallback = fallback;
            this.choice = fallback;
        }
    }

    /** 25, 50, 75 or 100 percent. */
    static int volume = 75;

    private Sounds() {}

    static void play(Event event) {
        float scale = event == Event.MINE ? 0.4f : 1.0f;
        MinecraftClient.getInstance().getSoundManager().play(PositionedSoundInstance.ui(
                SoundEvent.of(Identifier.of(LIST[event.choice][1])), 1.0f, scale * volume / 100.0f));
    }

    static void raw(String id, float pitch) {
        MinecraftClient.getInstance().getSoundManager().play(PositionedSoundInstance.ui(
                SoundEvent.of(Identifier.ofVanilla(id)), pitch, volume / 100.0f));
    }
}
'''
FILES['src/main/java/com/falcon/Ui.java'] = r'''package com.falcon;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gl.RenderPipelines;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.Identifier;

/** Shared look of the Falcon screens. */
final class Ui {
    static final int PANEL = 0xFA101116, SIDE = 0xFF0A0B0F, ROW = 0xFF191B23, HOVER = 0xFF232632,
            LINE = 0xFF262934, TEXT = 0xFFF2F3F7,
            MUTED = 0xFF858A9A, OFF = 0xFF353946;

    static int ACCENT = 0xFFE11D2E, ACTIVE = 0xFF24161B;
    private static final int[] THEMES = {0xFFE11D2E, 0xFF2F7BFF, 0xFF1FB65A, 0xFF9B51E0, 0xFFFF7A00, 0xFFFF3D9A, 0xFF00B8D4};

    private static final Identifier LOGO = Identifier.of("falcon", "icon.png");

    private Ui() {}

    static void theme(int index) {
        ACCENT = THEMES[index];
        int r = (ACCENT >> 16 & 255) / 10 + 16, g = (ACCENT >> 8 & 255) / 10 + 18, b = (ACCENT & 255) / 10 + 24;
        ACTIVE = 0xFF000000 | r << 16 | g << 8 | b;
    }

    static boolean in(double mx, double my, int x, int y, int w, int h) {
        return mx >= x && mx < x + w && my >= y && my < y + h;
    }

    static void logo(DrawContext ctx, int x, int y, int size) {
        ctx.drawTexture(RenderPipelines.GUI_TEXTURED, LOGO, x, y, 0.0f, 0.0f, size, size, size, size);
    }

    /** Rectangle with softened corners. */
    static void round(DrawContext ctx, int x, int y, int w, int h, int color) {
        ctx.fill(x + 2, y, x + w - 2, y + 1, color);
        ctx.fill(x + 1, y + 1, x + w - 1, y + 2, color);
        ctx.fill(x, y + 2, x + w, y + h - 2, color);
        ctx.fill(x + 1, y + h - 2, x + w - 1, y + h - 1, color);
        ctx.fill(x + 2, y + h - 1, x + w - 2, y + h, color);
    }

    /** Window with a logo and title bar. */
    static void window(DrawContext ctx, int x, int y, int w, int h, String title, String right) {
        TextRenderer font = MinecraftClient.getInstance().textRenderer;
        round(ctx, x - 1, y - 1, w + 2, h + 2, LINE);
        round(ctx, x, y, w, h, PANEL);
        logo(ctx, x + 7, y + 5, 16);
        ctx.drawTextWithShadow(font, "\u00a7lFALCON", x + 28, y + 9, ACCENT);
        ctx.drawTextWithShadow(font, title, x + 34 + font.getWidth("\u00a7lFALCON"), y + 9, TEXT);
        ctx.drawTextWithShadow(font, right, x + w - 8 - font.getWidth(right), y + 9, MUTED);
        ctx.fill(x, y + 26, x + w, y + 27, LINE);
    }

    static void button(DrawContext ctx, int x, int y, int w, int h, String label, boolean active, int mx, int my) {
        round(ctx, x, y, w, h, active ? ACCENT : in(mx, my, x, y, w, h) ? HOVER : ROW);
        ctx.drawCenteredTextWithShadow(MinecraftClient.getInstance().textRenderer, label, x + w / 2, y + (h - 8) / 2, TEXT);
    }

    static void toggle(DrawContext ctx, int x, int y, boolean on) {
        toggle(ctx, x, y, on ? 1.0f : 0.0f);
    }

    /** Pill switch; position runs from 0 (off) to 1 (on). */
    static void toggle(DrawContext ctx, int x, int y, float position) {
        round(ctx, x, y, 20, 10, position > 0.5f ? ACCENT : OFF);
        round(ctx, x + 1 + Math.round(position * 10), y + 1, 8, 8, TEXT);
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
import net.minecraft.client.MinecraftClient;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(InGameOverlayRenderer.class)
public class FireMixin {
    @Inject(method = "renderUnderwaterOverlay", at = @At("HEAD"), cancellable = true)
    private static void falcon$water(MinecraftClient client, MatrixStack m, VertexConsumerProvider v, CallbackInfo ci) {
        if (Module.CLEAR_WATER.on) ci.cancel();
    }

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
FILES['src/main/java/com/falcon/mixin/FpsMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.InactivityFpsLimiter;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(InactivityFpsLimiter.class)
public class FpsMixin {
    @Inject(method = "update", at = @At("RETURN"), cancellable = true)
    private void falcon$limit(CallbackInfoReturnable<Integer> cir) {
        if (Module.BACKGROUND_FPS.on && !MinecraftClient.getInstance().isWindowFocused()) {
            cir.setReturnValue(Math.min(cir.getReturnValue(), 10));
        }
    }
}
'''
FILES['src/main/java/com/falcon/mixin/GameRendererMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Effects;
import com.falcon.Module;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(GameRenderer.class)
public class GameRendererMixin {
    @Inject(method = "tiltViewWhenHurt", at = @At("HEAD"), cancellable = true)
    private void falcon$shake(CallbackInfo ci) {
        if (Module.NO_HURT_SHAKE.on) ci.cancel();
    }

    @Inject(method = "getFov", at = @At("RETURN"), cancellable = true)
    private void falcon$zoom(Camera camera, float tickProgress, boolean changingFov, CallbackInfoReturnable<Float> cir) {
        if (changingFov) cir.setReturnValue(cir.getReturnValueF() * Effects.zoom());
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
FILES['src/main/java/com/falcon/mixin/HudMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.hud.InGameHud;
import net.minecraft.util.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(InGameHud.class)
public class HudMixin {
    @Inject(method = "renderVignetteOverlay", at = @At("HEAD"), cancellable = true)
    private void falcon$vignette(CallbackInfo ci) {
        if (Module.NO_VIGNETTE.on) ci.cancel();
    }

    @Inject(method = "renderPortalOverlay", at = @At("HEAD"), cancellable = true)
    private void falcon$portal(CallbackInfo ci) {
        if (Module.NO_PORTAL.on) ci.cancel();
    }

    @Inject(method = "renderOverlay", at = @At("HEAD"), cancellable = true)
    private void falcon$overlay(DrawContext context, Identifier texture, float opacity, CallbackInfo ci) {
        if (Module.NO_PUMPKIN.on && texture.getPath().contains("pumpkin")) ci.cancel();
    }
}
'''
FILES['src/main/java/com/falcon/mixin/NetworkMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Effects;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayNetworkHandler;
import net.minecraft.entity.Entity;
import net.minecraft.network.packet.s2c.play.EntityStatusS2CPacket;
import net.minecraft.network.packet.s2c.play.WorldTimeUpdateS2CPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ClientPlayNetworkHandler.class)
public class NetworkMixin {
    @Inject(method = "onWorldTimeUpdate", at = @At("TAIL"))
    private void falcon$time(WorldTimeUpdateS2CPacket packet, CallbackInfo ci) {
        Effects.serverTime(packet.time());
    }

    @Inject(method = "onEntityStatus", at = @At("TAIL"))
    private void falcon$status(EntityStatusS2CPacket packet, CallbackInfo ci) {
        MinecraftClient c = MinecraftClient.getInstance();
        if (packet.getStatus() != 35 || c.world == null) return;
        Entity entity = packet.getEntity(c.world);
        if (entity != null) Effects.totem(entity);
    }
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
FILES['src/main/java/com/falcon/mixin/WorldMixin.java'] = r'''package com.falcon.mixin;

import com.falcon.Module;
import net.minecraft.world.World;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(World.class)
public class WorldMixin {
    @Inject(method = "getRainGradient", at = @At("HEAD"), cancellable = true)
    private void falcon$weather(CallbackInfoReturnable<Float> cir) {
        if (Module.NO_WEATHER.on && ((World) (Object) this).isClient()) cir.setReturnValue(0.0f);
    }
}
'''
FILES['src/main/resources/fabric.mod.json'] = r'''{
  "schemaVersion": 1,
  "id": "falcon",
  "version": "3.0.0",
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
  "client": ["FireMixin", "ShieldMixin", "HandledScreenAccessor", "HudMixin", "GameRendererMixin", "WorldMixin", "NetworkMixin", "FpsMixin"],
  "injectors": { "defaultRequire": 1 }
}
'''
