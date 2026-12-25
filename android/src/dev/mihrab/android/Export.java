package dev.mihrab.android;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/** Copies projects out of the app: one file as it is, anything else as a ZIP. Nothing but the JDK, so tests/apply/phone_export.test.mjs runs it as it is. */
final class Export {
    /** Regular files written, and what a ZIP cannot carry: a link that leads out of what is copied or to a folder, a socket, a file that cannot be read. */
    int files, skipped;
    private final Path root;
    private final List<Path> chosen = new ArrayList<>();

    /** Nothing outside the root is ever written, whatever the page asks for. */
    Export(File root) throws IOException { this.root = root.getCanonicalFile().toPath(); }

    void write(List<File> from, boolean zip, OutputStream out) throws IOException {
        for (File f : from) if (!inside(f)) throw new IOException("outside the projects: " + f);
        if (!zip) {
            try (InputStream in = new FileInputStream(from.get(0)); OutputStream to = out) { copy(in, to); }
            files = 1;
            return;
        }
        try (ZipOutputStream to = new ZipOutputStream(new BufferedOutputStream(out, 1 << 16))) {
            for (File f : from) chosen.add(f.getParentFile().getCanonicalFile().toPath().resolve(f.getName()));
            Set<String> used = new HashSet<>();
            for (File f : from) add(to, f, unused(f.getName(), used));
        }
    }

    /** a/index.js and b/index.js chosen together: a ZIP refuses a name it already has. */
    private static String unused(String name, Set<String> used) {
        int dot = name.lastIndexOf('.'); String base = dot > 0 ? name.substring(0, dot) : name, end = dot > 0 ? name.substring(dot) : "", free = name;
        for (int n = 2; !used.add(free); n++) free = base + " (" + n + ")" + end;
        return free;
    }

    /** A link is followed to what is copied anyway. A cloned project may link to ~/.npmrc, and its copy is given to others. */
    private boolean copied(File f) throws IOException {
        Path to = f.getCanonicalFile().toPath();
        for (Path each : chosen) if (to.startsWith(each)) return true;
        return false;
    }

    private boolean inside(File f) throws IOException { return f.getCanonicalFile().toPath().startsWith(root); }

    private void add(ZipOutputStream to, File f, String name) throws IOException {
        if (Files.isSymbolicLink(f.toPath()) && !(f.isFile() && copied(f))) { skipped++; return; } // a link to a folder may lead back to itself
        if (f.isDirectory()) {
            File[] all = f.listFiles();
            if (all == null) { skipped++; return; }
            put(to, f, name + "/"); to.closeEntry(); // an empty folder is part of the project
            Arrays.sort(all);
            for (File each : all) add(to, each, name + "/" + each.getName());
        } else if (f.isFile() && f.canRead()) {
            InputStream in;
            try { in = new FileInputStream(f); } catch (FileNotFoundException gone) { skipped++; return; }
            try (in) { put(to, f, name); copy(in, to); to.closeEntry(); }
            files++;
        } else skipped++;
    }

    private static void put(ZipOutputStream to, File f, String name) throws IOException {
        ZipEntry e = new ZipEntry(name); e.setTime(f.lastModified()); to.putNextEntry(e);
    }

    private static void copy(InputStream in, OutputStream to) throws IOException {
        byte[] b = new byte[1 << 16];
        for (int n; (n = in.read(b)) > 0; ) to.write(b, 0, n);
    }
}
