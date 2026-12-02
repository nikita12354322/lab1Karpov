#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>
#ifdef THREADS
#include <pthread.h>
#endif
#ifdef OMP
#include <omp.h>
#endif
#ifdef MPI
#include <mpi.h>
#endif

typedef struct {
    unsigned long long id, workers, steps, accepted;
    double sum, sumsq;
} Task;

static double uniform(uint64_t *s) {
    uint64_t x = *s;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *s = x;
    return (((x * UINT64_C(2685821657736338717)) >> 11) + 0.5)
           / 9007199254740992.0;
}

static void metropolis(Task *t) {
    uint64_t seed = UINT64_C(0x9e3779b97f4a7c15) ^
                    ((t->id + 1) * UINT64_C(0xbf58476d1ce4e5b9));
    unsigned long long n = t->steps / t->workers +
                           (t->id < t->steps % t->workers);
    double x = 0.0;
    for (unsigned long long i = 0; i < n + 1000; ++i) {
        double y = x + 4.0 * uniform(&seed) - 2.0;
        double ratio = 0.5 * (x*x - y*y);
        int accept = (ratio >= 0.0 ||
                      uniform(&seed) < exp(ratio));
        if (accept) x = y;
        if (i >= 1000) {
            t->sum += x;
            t->sumsq += x*x;
            t->accepted += accept;
        }
    }
}

#ifndef MPI
static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
}
#endif

#ifdef THREADS
static void *thread_main(void *arg) {
    metropolis((Task *)arg);
    return NULL;
}
#endif

int main(int argc, char **argv) {
#ifdef MPI
    MPI_Init(&argc, &argv);
    int rank, p;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &p);
    if (argc != 2) {
        if (rank == 0)
            fprintf(stderr, "Usage: program STEPS\n");
        MPI_Abort(MPI_COMM_WORLD, 2);
    }
#else
    if (argc != 3) {
        fprintf(stderr, "Usage: program STEPS WORKERS\n");
        return 2;
    }
    int p = atoi(argv[2]);
    if (p < 1 || p > 256) return 2;
#endif

    unsigned long long steps = strtoull(argv[1], NULL, 10);
    if (!steps) return 2;
    double sum = 0, sumsq = 0, elapsed = 0;
    unsigned long long accepted = 0;

#ifdef MPI
    Task t = {
        .id = (unsigned)rank,
        .workers = (unsigned)p,
        .steps = steps
    };
    MPI_Barrier(MPI_COMM_WORLD);
    double start = MPI_Wtime();
    metropolis(&t);
    double local[3] = {t.sum, t.sumsq, (double)t.accepted};
    double global[3] = {0, 0, 0};
    MPI_Reduce(local, global, 3, MPI_DOUBLE, MPI_SUM,
               0, MPI_COMM_WORLD);
    double local_elapsed = MPI_Wtime() - start;
    MPI_Reduce(&local_elapsed, &elapsed, 1, MPI_DOUBLE,
               MPI_MAX, 0, MPI_COMM_WORLD);
    sum = global[0];
    sumsq = global[1];
    accepted = (unsigned long long)global[2];
    if (rank == 0) {
        printf("METHOD=c_mpi WORKERS=%d STEPS=%llu SECONDS=%.8f MEAN=%.8f VAR=%.8f ACCEPT=%.8f\n",
               p, steps, elapsed, sum/steps,
               sumsq/steps-(sum/steps)*(sum/steps),
               (double)accepted/steps);
    }
    MPI_Finalize();
    return 0;
#else
    double start = now();
#ifdef THREADS
    pthread_t *threads = calloc((size_t)p, sizeof(*threads));
    Task *t = calloc((size_t)p, sizeof(*t));
    if (!threads || !t) {
        perror("calloc");
        return 2;
    }
    for (int i = 0; i < p; ++i) {
        t[i].id = i;
        t[i].workers = p;
        t[i].steps = steps;
        if (pthread_create(&threads[i], NULL,
                           thread_main, &t[i])) return 2;
    }
    for (int i = 0; i < p; ++i) {
        pthread_join(threads[i], NULL);
        sum += t[i].sum;
        sumsq += t[i].sumsq;
        accepted += t[i].accepted;
    }
    free(threads);
    free(t);
    const char *method = "pthreads";
#else
    int actual = 0;
    omp_set_dynamic(0);
#pragma omp parallel num_threads(p) reduction(+:sum,sumsq,accepted)
    {
        Task t = {
            .id = (unsigned)omp_get_thread_num(),
            .workers = (unsigned)omp_get_num_threads(),
            .steps = steps
        };
#pragma omp single
        actual = omp_get_num_threads();
        metropolis(&t);
        sum += t.sum;
        sumsq += t.sumsq;
        accepted += t.accepted;
    }
    p = actual;
    const char *method = "openmp";
#endif
    elapsed = now() - start;
    printf("METHOD=%s WORKERS=%d STEPS=%llu SECONDS=%.8f MEAN=%.8f VAR=%.8f ACCEPT=%.8f\n",
           method, p, steps, elapsed,
           sum/steps, sumsq/steps-(sum/steps)*(sum/steps),
           (double)accepted/steps);
    return 0;
#endif
}