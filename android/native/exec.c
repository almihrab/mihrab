/*
 * Since Android 10 an app may not execute a file from its own folder, only load it: an executable goes in the package as a library.
 * But Git runs hooks and asks for passwords through scripts, and a project has scripts of its own. So every program the server starts
 * loads this (LD_PRELOAD), and what Android would refuse is handed to a program it accepts:
 *   a script   → its interpreter, by the name in its first line;
 *   a program  → the system's linker, which loads it and runs it.
 * It also finds the interpreters that Android keeps elsewhere: /usr/bin/env, and the shell that Termux's Git was built with.
 * Not covered: posix_spawn, which calls the C library's own execve.
 */
#include <dlfcn.h>
#include <elf.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef LINKER /* tests/android/exec.test.sh sets its own, and folders of its own */
#define LINKER "/system/bin/linker64"
#define DATA "/data/"
#define PACKAGE "/data/app/"
#define SYSTEM "/system/bin/"
#endif
extern char **environ;
typedef int (*execve_t)(const char *, char *const[], char *const[]);

/* Found once, before any fork: the loader takes a lock, and a fork of a program with threads may leave it held forever. */
static execve_t real;
static char preload[PATH_MAX + 16];

__attribute__((constructor)) static void start(void) {
	Dl_info me;
	real = (execve_t) dlsym(RTLD_NEXT, "execve");
	if (dladdr((void *) start, &me)) snprintf(preload, sizeof preload, "LD_PRELOAD=%s", me.dli_fname);
}

static size_t count(char *const v[]) { size_t n = 0; while (v && v[n]) n++; return n; }

/* The folder that holds usr/, from HOME's sibling; the server sets it once and children inherit it. */
static const char *prefix(char *const env[]) {
	for (; env && *env; env++) if (!strncmp(*env, "MIHRAB_USR=", 11)) return *env + 11;
	return getenv("MIHRAB_USR");
}

/* /usr/bin/env, or Termux's own sh: by its name, from the app and then from the system. Nothing else is looked for: a missing program is missing. */
static const char *find(const char *path, const char *usr, char *buf) {
	if ((strncmp(path, "/usr/", 5) && strncmp(path, "/bin/", 5) && strncmp(path, "/data/data/com.termux/", 22)) || !access(path, F_OK)) return path;
	const char *name = strrchr(path, '/') + 1;
	if (usr && snprintf(buf, PATH_MAX, "%s/bin/%s", usr, name) < PATH_MAX && !access(buf, X_OK)) return buf;
	if (snprintf(buf, PATH_MAX, SYSTEM "%s", name) < PATH_MAX && !access(buf, X_OK)) return buf;
	return path;
}

/* Android executes from the package's library folder and from the system, and nowhere else. */
static int allowed(const char *path) {
	char real[PATH_MAX];
	return !realpath(path, real) || strncmp(real, DATA, sizeof DATA - 1) || !strncmp(real, PACKAGE, sizeof PACKAGE - 1);
}

static int run(const char *path, char *const argv[], char *const env[], int depth) {
	const char *usr = prefix(env);
	char other[PATH_MAX], head[1024];
	path = find(path, usr, other);
	if (allowed(path)) return real(path, argv, env);
	if (access(path, X_OK)) return -1;
	int fd = open(path, O_RDONLY | O_CLOEXEC);
	if (fd < 0) return -1;
	ssize_t got = read(fd, head, sizeof head - 1);
	close(fd);
	if (got < 0) { if (errno == EISDIR) errno = EACCES; return -1; } /* a folder of that name: execvpe goes on to the next in PATH */
	head[got] = 0;
	size_t n = count(argv);
	char *next[n + 4];
	size_t k = 0;
	if (got > SELFMAG && !memcmp(head, ELFMAG, SELFMAG)) {
		char full[PATH_MAX]; /* the linker takes nothing but a full path */
		if (*path != '/') {
			if (!getcwd(full, sizeof full)) return -1;
			size_t len = strlen(full);
			if (snprintf(full + len, sizeof full - len, "/%s", path) >= (int) (sizeof full - len)) { errno = ENAMETOOLONG; return -1; }
			path = full;
		}
		next[k++] = LINKER;
		next[k++] = (char *) path;
		for (size_t i = 1; i < n; i++) next[k++] = argv[i];
		next[k] = NULL;
		return real(LINKER, next, env);
	}
	if (strncmp(head, "#!", 2)) { errno = ENOEXEC; return -1; }
	if (depth > 3) { errno = ELOOP; return -1; }
	char *line = head + 2, *end = strchr(line, '\n');
	if (!end && got < (ssize_t) sizeof head - 1) end = head + got; /* one line, and no newline after it */
	if (!end) { errno = ENOEXEC; return -1; }
	while (end > line && strchr(" \t\r", end[-1])) end--;
	*end = 0;
	line += strspn(line, " \t");
	char *arg = line + strcspn(line, " \t");
	if (*arg) { *arg++ = 0; arg += strspn(arg, " \t"); }
	next[k++] = line;
	if (*arg) next[k++] = arg; /* one argument, however many words: as Linux does */
	next[k++] = (char *) path;
	for (size_t i = 1; i < n; i++) next[k++] = argv[i];
	next[k] = NULL;
	return run(line, next, env, depth + 1);
}

/* VS Code takes LD_PRELOAD out of what it starts, so each program gives it to the next. */
__attribute__((visibility("default"))) int execve(const char *path, char *const argv[], char *const env[]) {
	size_t n = count(env), k = 0;
	char *with[n + 2];
	if (*preload && prefix(env)) {
		for (size_t i = 0; i < n; i++) if (strncmp(env[i], "LD_PRELOAD=", 11)) with[k++] = env[i];
		with[k++] = preload;
		with[k] = NULL;
		env = with;
	}
	return run(path, argv, env, 0);
}

/* The C library's own versions call its own execve, not this one. */
__attribute__((visibility("default"))) int execv(const char *path, char *const argv[]) { return execve(path, argv, environ); }

/* A script with no first line of its own goes to the shell. Only the execs that take a name do so, in every C library. */
static int orshell(const char *path, char *const argv[], char *const env[]) {
	execve(path, argv, env);
	if (errno != ENOEXEC) return -1;
	size_t n = count(argv), k = 0;
	char *next[n + 3];
	next[k++] = "sh";
	next[k++] = (char *) path;
	for (size_t i = 1; i < n; i++) next[k++] = argv[i];
	next[k] = NULL;
	return execve("/bin/sh", next, env);
}

__attribute__((visibility("default"))) int execvpe(const char *file, char *const argv[], char *const env[]) {
	if (strchr(file, '/')) return orshell(file, argv, env);
	const char *dirs = getenv("PATH");
	int denied = 0;
	for (const char *d = dirs ? dirs : "/system/bin"; ; ) {
		size_t len = strcspn(d, ":");
		char path[PATH_MAX];
		if (snprintf(path, sizeof path, "%.*s/%s", (int) (len ? len : 1), len ? d : ".", file) < (int) sizeof path) {
			if (!access(path, F_OK)) orshell(path, argv, env); /* not in this folder, whatever find() knows */
			if (errno == EACCES) denied = 1;
			else if (errno != ENOENT && errno != ENOTDIR) return -1;
		}
		if (!d[len]) break;
		d += len + 1;
	}
	errno = denied ? EACCES : ENOENT;
	return -1;
}

__attribute__((visibility("default"))) int execvp(const char *file, char *const argv[]) { return execvpe(file, argv, environ); }

#define COLLECT(first) \
	va_list ap; size_t n = 1; \
	va_start(ap, first); while (va_arg(ap, char *)) n++; va_end(ap); \
	char *argv[n + 1]; argv[0] = (char *) first; \
	va_start(ap, first); for (size_t i = 1; i <= n; i++) argv[i] = va_arg(ap, char *)

__attribute__((visibility("default"))) int execl(const char *path, const char *arg, ...) { COLLECT(arg); va_end(ap); return execve(path, argv, environ); }
__attribute__((visibility("default"))) int execlp(const char *file, const char *arg, ...) { COLLECT(arg); va_end(ap); return execvpe(file, argv, environ); }
__attribute__((visibility("default"))) int execle(const char *path, const char *arg, ...) {
	COLLECT(arg);
	char *const *env = va_arg(ap, char *const *);
	va_end(ap);
	return execve(path, argv, env);
}
