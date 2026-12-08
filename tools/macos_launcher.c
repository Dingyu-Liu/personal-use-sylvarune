/* Minimal native launcher. Resolves the bundled pack from its own executable;
 * no Python, shell, server, working directory, or external Godot installation. */
#include <mach-o/dyld.h>
#include <limits.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    char raw[PATH_MAX], path[PATH_MAX], engine[PATH_MAX], resources[PATH_MAX], pack[PATH_MAX];
    uint32_t size = sizeof(raw);
    if (_NSGetExecutablePath(raw, &size) != 0 || !realpath(raw, path)) return 1;
    char *slash = strrchr(path, '/');
    if (!slash) return 1;
    *slash = '\0';
    snprintf(engine, sizeof(engine), "%s/GodotRuntime", path);
    snprintf(resources, sizeof(resources), "%s/../Resources", path);
    snprintf(pack, sizeof(pack), "%s/game.pck", resources);
    if (access(engine, X_OK) || access(pack, R_OK)) {
        fprintf(stderr, "SylvaRune: required bundled runtime or game pack is missing.\n");
        return 2;
    }
    /* Pass optional developer diagnostics through. LaunchServices -psn is not
       a Godot flag and is ignored. Finder launching supplies no extra flags. */
    char **args = calloc((size_t)argc + 8, sizeof(char *));
    if (!args) return 3;
    int next = 0;
    args[next++] = engine;
    args[next++] = "--path"; args[next++] = resources;
    args[next++] = "--main-pack"; args[next++] = pack;
    for (int i = 1; i < argc; ++i)
        if (strncmp(argv[i], "-psn_", 5) != 0) args[next++] = argv[i];
    args[next] = NULL;
    chdir(resources);
    execv(engine, args);
    perror("SylvaRune could not start its bundled runtime");
    free(args);
    return 4;
}
