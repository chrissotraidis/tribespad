#ifndef TRIBESPAD_MAC_SESSION_LOG_H
#define TRIBESPAD_MAC_SESSION_LOG_H
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

/* Redirect stdout and stderr to <dir>/<stem>.log, rotating any prior file to
   <dir>/<stem>.previous.log. Both descriptors share one open file description
   so stdout and stderr writes never overwrite each other. When
   TRIBESPAD_KEEP_STDIO is set, leave stdio untouched and return 1. */
static inline int tb_redirect_session_log_in_dir(const char *dir, const char *stem) {
    if (getenv("TRIBESPAD_KEEP_STDIO")) return 1;
    if (!dir || !dir[0] || !stem || !stem[0]) return 0;
    char current[4096], previous[4096];
    int n1 = snprintf(current, sizeof current, "%s/%s.log", dir, stem);
    int n2 = snprintf(previous, sizeof previous, "%s/%s.previous.log", dir, stem);
    if (n1 <= 0 || (size_t)n1 >= sizeof current || n2 <= 0 || (size_t)n2 >= sizeof previous) return 0;
    (void)rename(current, previous);
    int fd = open(current, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) return 0;
    fflush(stdout);
    fflush(stderr);
    if (dup2(fd, STDOUT_FILENO) < 0 || dup2(fd, STDERR_FILENO) < 0) {
        if (fd != STDOUT_FILENO && fd != STDERR_FILENO) close(fd);
        return 0;
    }
    if (fd != STDOUT_FILENO && fd != STDERR_FILENO) close(fd);
    setvbuf(stdout, NULL, _IOLBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);
    return 1;
}
#endif
