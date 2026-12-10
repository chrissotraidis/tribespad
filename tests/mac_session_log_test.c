#include "../port/apple/mac_session_log.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char **argv) {
    assert(argc == 4);
    const char *dir = argv[1];
    const char *stem = argv[2];
    const char *tag = argv[3];
    if (strcmp(tag, "bad-dir") == 0) {
        assert(tb_redirect_session_log_in_dir(dir, stem) == 0);
        return 0;
    }
    assert(tb_redirect_session_log_in_dir(dir, stem) == 1);
    fprintf(stdout, "stdout:%s\n", tag);
    fprintf(stderr, "stderr:%s\n", tag);
    fflush(stdout);
    return 0;
}
