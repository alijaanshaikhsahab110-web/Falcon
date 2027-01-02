# Test files and the GitHub build steps. Run by falcon_project.py.
TEST = {}
TEST['src/gametest/java/com/falcon/test/FalconTest.java'] = r'''package com.falcon.test;

import com.falcon.BlockEspScreen;
import com.falcon.Esp;
import com.falcon.Falcon;
import com.falcon.MenuScreen;
import com.falcon.Module;
import com.falcon.SoundScreen;
import com.falcon.Sounds;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.client.gui.screen.ingame.InventoryScreen;
import net.minecraft.entity.Entity;
import net.minecraft.entity.passive.CowEntity;
import net.minecraft.registry.Registries;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;

/** Starts a real game and exercises the client. */
public class FalconTest implements FabricClientGameTest {
    private static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError("FAILED: " + what);
        System.out.println("PASSED: " + what);
    }

    @Override
    public void runTest(ClientGameTestContext context) {
        for (String[] sound : Sounds.LIST) {
            if (sound[1].startsWith("falcon:")) continue;
            check(Registries.SOUND_EVENT.containsId(Identifier.ofVanilla(sound[1])), "sound exists " + sound[1]);
        }
        try (TestSingleplayerContext game = context.worldBuilder().create()) {
            game.getClientWorld().waitForChunksRender();
            game.getServer().runCommand("gamemode creative @a");
            game.getServer().runCommand("execute as @a at @s run tp @s ~ ~ ~ 0 20");
            game.getServer().runCommand("execute at @a run setblock ~2 ~ ~3 minecraft:chest");
            game.getServer().runCommand("execute at @a run setblock ~-2 ~ ~3 minecraft:diamond_ore");
            game.getServer().runCommand("execute at @a run summon minecraft:cow ~ ~ ~3 {NoAI:1b}");
            game.getServer().runCommand("item replace entity @a weapon.offhand with minecraft:shield");
            game.getServer().runCommand("item replace entity @a armor.head with minecraft:diamond_helmet");
            context.waitTicks(20);

            context.runOnClient(client -> {
                for (Module m : Module.values()) if (!m.on) Falcon.toggle(m);
            });
            context.waitTicks(60);
            check(context.computeOnClient(client -> Esp.boxCount()) >= 2, "block ESP finds chest and diamond");
            context.runOnClient(client -> {
                client.getToastManager().clear();
                client.inGameHud.getChatHud().clear(false);
            });
            context.waitTicks(2);
            context.takeScreenshot("1-hud");

            game.getServer().runCommand("execute as @a at @s run tp @s ~ ~ ~ 18 20");
            context.waitTicks(5);
            context.getInput().holdMouse(0);
            context.waitTicks(20);
            context.getInput().releaseMouse(0);
            float yaw = context.computeOnClient(client -> client.player.getYaw());
            check(Math.abs(net.minecraft.util.math.MathHelper.wrapDegrees(yaw)) < 6.0f, "aim assist turns to the mob, yaw " + yaw);

            context.waitTicks(20);
            int hits = Falcon.hits;
            context.runOnClient(client -> {
                for (Entity e : client.world.getEntities()) {
                    if (e instanceof CowEntity) {
                        client.interactionManager.attackEntity(client.player, e);
                        break;
                    }
                }
            });
            context.waitTicks(2);
            check(Falcon.hits == hits + 1, "hit sound fires");
            game.getServer().runCommand("kill @e[type=minecraft:cow]");
            context.waitTicks(10);
            check(Falcon.kills == 1, "kill sound fires");

            int breaks = Falcon.breaks;
            context.runOnClient(client -> {
                BlockPos chest = client.player.getBlockPos().add(2, 0, 3);
                client.interactionManager.attackBlock(chest, Direction.UP);
            });
            context.waitTicks(5);
            check(Falcon.breaks == breaks + 1, "break sound fires");

            context.setScreen(() -> new MenuScreen(null));
            context.waitTicks(10);
            context.runOnClient(client -> client.getToastManager().clear());
            context.waitTicks(2);
            context.takeScreenshot("2-menu");
            double[] side = context.computeOnClient(client -> {
                int[] p = ((MenuScreen) client.currentScreen).tabCenter(5);
                double scale = client.getWindow().getScaleFactor();
                return new double[] {p[0] * scale, p[1] * scale};
            });
            context.getInput().setCursorPos(side[0], side[1]);
            context.getInput().pressMouse(0);
            context.waitTicks(8);
            context.takeScreenshot("3-menu-sound");
            boolean fps = Module.FPS.on;
            double[] at = context.computeOnClient(client -> {
                int[] p = ((MenuScreen) client.currentScreen).rowCenter(Module.FPS);
                double scale = client.getWindow().getScaleFactor();
                return new double[] {p[0] * scale, p[1] * scale};
            });
            context.getInput().setCursorPos(at[0], at[1]);
            context.getInput().pressMouse(0);
            context.waitTicks(2);
            check(Module.FPS.on != fps, "clicking a module toggles it");

            double[] look = context.computeOnClient(client -> {
                int[] p = ((MenuScreen) client.currentScreen).tabCenter(2);
                double scale = client.getWindow().getScaleFactor();
                return new double[] {p[0] * scale, p[1] * scale};
            });
            context.getInput().setCursorPos(look[0], look[1]);
            context.getInput().pressMouse(0);
            context.waitTicks(8);
            context.takeScreenshot("3-menu-visual");

            context.setScreen(() -> null);
            game.getServer().runCommand("tellraw @a \"hello Player0\"");
            game.getServer().runCommand("weather rain");
            game.getServer().runCommand("execute at @a run summon minecraft:zombie ~ ~ ~4 {NoAI:1b,equipment:{offhand:{id:\"minecraft:totem_of_undying\"}}}");
            context.waitTicks(20);
            game.getServer().runCommand("damage @e[type=minecraft:zombie,limit=1] 100");
            context.waitTicks(40);
            check(Falcon.pops == 1, "totem pop alert fires");
            check(Falcon.pings >= 1, "mention ping fires");
            check(context.computeOnClient(client -> client.world.getRainGradient(1.0f)) == 0.0f, "weather stays off");
            game.getServer().runCommand("gamemode survival @a");
            context.waitTicks(5);
            game.getServer().runCommand("damage @a 2 minecraft:mob_attack by @e[type=minecraft:zombie,limit=1]");
            context.waitTicks(3);
            context.runOnClient(client -> client.getToastManager().clear());
            context.takeScreenshot("6-combat");
            game.getServer().runCommand("gamemode creative @a");

            context.setScreen(() -> new BlockEspScreen(null));
            context.waitTicks(5);
            context.takeScreenshot("4-blocks");
            context.setScreen(() -> new SoundScreen(null, Sounds.Event.HIT));
            context.waitTicks(5);
            context.takeScreenshot("5-sounds");
            context.setScreen(() -> new InventoryScreen(net.minecraft.client.MinecraftClient.getInstance().player));
            context.waitTicks(5);
            context.setScreen(() -> null);
            context.runOnClient(client -> {
                for (Module m : Module.values()) if (m.on) Falcon.toggle(m);
            });
            context.waitTicks(10);
            check(true, "every module turns on and off without crashing");
        }
    }
}
'''
TEST['src/gametest/resources/fabric.mod.json'] = r'''{
  "schemaVersion": 1,
  "id": "falcon-test",
  "version": "1.0.0",
  "environment": "client",
  "entrypoints": { "fabric-client-gametest": ["com.falcon.test.FalconTest"] }
}
'''
for path, text in TEST.items():
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)

# On GitHub: build, then start a real game to test it. Problems are written to build.log.
if os.environ.get('GITHUB_ACTIONS'):
    import glob, subprocess, sys

    def sh(*args):
        try:
            run = subprocess.run(args, capture_output=True, text=True, timeout=1200)
            code, out = run.returncode, run.stdout + run.stderr
        except Exception as error:
            code, out = 1, str(error)
        print(out)
        return code, out

    def git(*args):
        sh('git', *args)

    git('config', 'user.name', 'github-actions')
    git('config', 'user.email', 'github-actions@users.noreply.github.com')
    code, log = sh('gradle', 'build')
    if not code:
        code, out = sh('xvfb-run', '-a', '-s', '-screen 0 1280x720x24', 'gradle', 'runClientGameTest')
        log = out
        shots = sorted(glob.glob('build/**/screenshots/*.png', recursive=True))
        if shots:
            sheet = Image.new('RGB', (1708, 480 * ((len(shots) + 1) // 2)))
            for i, name in enumerate(shots):
                sheet.paste(Image.open(name).convert('RGB').resize((854, 480)), (854 * (i % 2), 480 * (i // 2)))
            sheet.save('shots.jpg', quality=85)
            git('checkout', '-q', '-B', 'test-results')
            git('add', '-f', 'shots.jpg')
            git('commit', '-q', '-m', 'test screenshots')
            git('push', '-f', 'origin', 'test-results')
            git('checkout', '-q', 'main')
    keep = [line for line in log.splitlines() if any(w in line for w in ('PASSED', 'FAILED', 'rror', 'xception', 'Caused', '.java:', 'went wrong'))]
    if code:
        open('build.log', 'w').write('\n'.join(keep[-150:]) + '\n----- end -----\n' + log[-6000:])
        git('add', '-f', 'build.log')
        git('commit', '-q', '-m', 'build log')
        git('pull', '--rebase', '-X', 'theirs')
        git('push')
        sys.exit(1)
    # A passing run leaves only the PASSED lines behind.
    open('build.log', 'w').write('\n'.join(line for line in log.splitlines() if 'PASSED' in line) or 'passed')
    git('add', '-f', 'build.log')
    git('commit', '-q', '-m', 'test passed')
    git('pull', '--rebase', '-X', 'theirs')
    git('push')
