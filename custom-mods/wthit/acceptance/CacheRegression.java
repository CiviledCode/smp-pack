package dev.grxm.wthit.acceptance;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import net.fabricmc.api.ModInitializer;

/** Executes the actual WTHIT formatter and Inline-transformed Minecraft Style. */
public final class CacheRegression implements ModInitializer {
    private static void check(boolean value, String message) {
        if (!value) throw new AssertionError(message);
    }
    private static Object call(Object target, String method, Class<?> type, Object value) throws Exception {
        return target.getClass().getMethod(method, type).invoke(target, value);
    }
    private static void run() throws Exception {
        Gson gson = new GsonBuilder().serializeNulls().create();
        JsonObject legacy = gson.fromJson(Files.readString(Path.of(System.getProperty("wthit.fixture"))), JsonObject.class);
        Class<?> formatter = Class.forName("mcp.mobius.waila.config.WailaConfig$Formatter");
        Class<?> text = Class.forName("net.minecraft.class_2561");
        Class<?> style = Class.forName("net.minecraft.class_2583");
        Class<?> inline = Class.forName("com.samsthenerd.inline.impl.InlineStyle");
        Object current = gson.fromJson(legacy.getAsJsonObject("formatter"), formatter);
        formatter.getMethod("setRegistryName", String.class).invoke(current, "§e%s");
        Field cache = formatter.getDeclaredField("styles");
        cache.setAccessible(true);
        Object name = text.getMethod("method_43470", String.class).invoke(null, "Regression block");
        // Old artifact reproduces the supplied exception here, using the saved
        // config's real deserialized cache, without manually corrupting a Style.
        for (int cycle = 0; cycle < 3; cycle++) {
            for (String provider : List.of("blockName", "entityName")) {
                Object result = formatter.getMethod(provider, Object.class).invoke(current, name);
                check(text.getMethod("getString").invoke(result).equals("Regression block"), "name preserved");
                Object formattedStyle = text.getMethod("method_10866").invoke(result);
                Object color = style.getMethod("method_10973").invoke(formattedStyle);
                check(color != null && (int) color.getClass().getMethod("method_27716").invoke(color) == 0xffffff,
                    "white tooltip formatting preserved");
                check(inline.getMethod("getComponents").invoke(formattedStyle) instanceof Set, "Inline storage initialized");
            }
            check(!((Map<?, ?>) cache.get(current)).isEmpty(), "formatter populated its runtime cache");
            String saved = gson.toJson(current);
            check(!gson.fromJson(saved, JsonObject.class).has("styles"), "runtime cache must not be serialized");
            check(saved.contains("blockName"), "user formatter preferences remain serializable");
            current = gson.fromJson(saved, formatter);
            check(((Map<?, ?>) cache.get(current)).isEmpty(), "reload starts with a fresh cache");
            check(formatter.getMethod("getRegistryName").invoke(current).equals("§e%s"), "custom formatter preference preserved");
        }
        check(Modifier.isTransient(cache.getModifiers()), "cache marked transient");
        System.out.println("PASS: legacy config, actual block/entity formatting and color, three save/reload cycles");

        Class<?> component = Class.forName("com.samsthenerd.inline.impl.InlineStyle$ISComponent");
        Object size = inline.getField("SIZE_MODIFIER_COMP").get(null);
        Object hidden = inline.getField("HIDDEN_COMP").get(null);
        Object empty = style.getField("field_24360").get(null);
        Object child = call(empty, "method_36139", int.class, 0x123456);
        inline.getMethod("setComponent", component, Object.class).invoke(child, size, 2.0);
        Object bold = call(child, "method_10982", Boolean.class, true);
        check(inline.getMethod("getComponent", component).invoke(bold, size).equals(2.0), "bold preserves Inline data");
        Object parent = call(empty, "method_36139", int.class, 0xabcdef);
        inline.getMethod("setComponent", component, Object.class).invoke(parent, hidden, true);
        Object merged = call(bold, "method_27702", style, parent);
        check(inline.getMethod("getComponent", component).invoke(merged, size).equals(2.0), "child component preserved");
        check(inline.getMethod("getComponent", component).invoke(merged, hidden).equals(true), "parent component inherited");
        System.out.println("PASS: unchanged Inline components survive formatting and parent inheritance");
    }
    @Override public void onInitialize() {
        try {
            run();
            System.out.println("WTHIT_REGRESSION_PASS");
            System.out.flush();
            System.exit(0);
        } catch (Throwable failure) {
            failure.printStackTrace();
            System.out.println("WTHIT_REGRESSION_FAIL");
            System.out.flush();
            System.exit(1);
        }
    }
}
