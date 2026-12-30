/* Two people over the network against two computer teams.
 * The game's own network battle knows computer teams (+0x2A0 of a team is 0): its lobby only never adds one.
 * When the two players take nations NATION_A and NATION_B, both copies add the same two teams. */
typedef unsigned char u8; typedef unsigned int u32;
#define BASE ((u8 *)0x51F128)
#define TEAM 0x2A8
#define COUNT (*(u8 *)0x51C568)
#define TEAMS (*(u32 *)0x5206F0)
extern u32 coop_on;
static u32 last, turn;
u32 coop_on = 0;
static u8 tmp[TEAM + 8] = { 1 };
static void copy(u8 *to, const u8 *from, u32 n) { while (n--) *to++ = *from++; }

void coop_teams(void)
{
    u32 a = BASE[0x28E], b = BASE[TEAM + 0x28E], n, i;
    u8 *rec = BASE + 2 * TEAM;

    coop_on = turn = last = 0;
    if (COUNT != 2 || !((a == NATION_A && b == NATION_B) || (a == NATION_B && b == NATION_A)))
        return;
    for (n = 0; n < 6 && COUNT < 4; n++) {
        if (n == a || n == b)
            continue;
        for (i = 0; i < sizeof tmp; i++)
            tmp[i] = 0;
        ((void(__thiscall *)(void *, void *, u32))0x482660)(tmp, *(void **)0x51BA54, n);
        copy(rec, BASE, TEAM);
        copy(rec + 0x270, tmp + 0x270, 0x1C);
        rec[0x28E] = n;
        for (i = 0; i < 8; i++) {
            u8 *pig = rec + 0x70 + i * 0x40, *from = BASE + 0x70 + i * 0x40;
            copy(pig, tmp + 0x70 + i * 0x40, 0x40);
            pig[0] = from[0];
            pig[1] = from[1]; /* the class: as in the first player's team */
            pig[7] = n;
        }
        rec[0x2A0] = 0; /* the computer */
        rec += TEAM;
        COUNT++;
    }
    TEAMS = COUNT;
    coop_on = 1;
}

/* What the turn manager does next: 0 goes on, 1 nobody left, 2 the computer won, 3 people won */
u32 __fastcall coop_result(u8 *manager)
{
    u32 r = ((u32(__thiscall *)(void *))0x4966A0)(manager), people, computers;

    if (!coop_on || !*(u8 *)0x51ABC8 || manager[0x33D] == 1)
        return r;
    people = *(u32 *)(manager + 0x348);
    computers = *(u32 *)(manager + 0x34C);
#ifdef TEST_WIN
    { static u32 n = 1; if (++n > TEST_WIN + 1) computers = 0, n = 1; }
#endif
    return people ? (computers ? 0 : 3) : computers ? 2 : 1;
}

/* ---- the same bots' turns in both copies ----
 * The game gives a computer player real time: its clock, path search, waits and pauses for thought depend on the
 * speed of the machine. In a co-operative battle they follow the count of ticks instead. */
#define CLOCK (*(u32 *)0x520878)  /* the turn's clock, 10 ms */
#define LOCAL (*(u8 *)0x4D1900)   /* 0: the clock comes with the other player's input */
#define MANAGER (*(u8 **)0x537F24)
#define GAME (*(u8 **)0x520668)

static u32 on(void) { return coop_on && *(u8 *)0x51ABC8; }

#ifdef TRACE
static void *tf;
static void trace(u8 *player)
{
    u32 r[20], n = 0, i, h; u8 *o;
    if (!tf) tf = (*(void *(__stdcall **)(const char *, u32, u32, void *, u32, u32, void *))0x54F47C)("coop-trace.bin", 0x40000000, 1, 0, 2, 0, 0);
    for (i = 0; i < 20; i++) r[i] = 0;
    r[0] = turn; r[1] = last; r[2] = *(u32 *)0x4DB8DC; r[3] = *(u32 *)(MANAGER + 0x510); r[4] = player ? *(u32 *)player : 0;
    r[5] = LOCAL; r[6] = *(u32 *)(MANAGER + 0x490); r[7] = *(u32 *)(MANAGER + 0x494);
    for (o = *(u8 **)0x537FBC; o && n < 4096; o = *(u8 **)(o + 4), n++) {
        u8 *p = *(u8 **)(o + 0x18);
        r[8]++;
        if (!p) continue;
        for (h = 2166136261u, i = 0; i < 3; i++) h = (h ^ ((u32 *)(p + 4))[i]) * 16777619u;
        if (*(u32 *)(o + 0x38) == 0x1357) r[9] += h; else r[10] += h, r[11]++;
    }
    if (player && *(u32 *)player == 0x4BC690) {
        r[12] = *(u32 *)(player + 0x440); r[13] = *(u32 *)(player + 0x450); r[14] = *(u32 *)(player + 0x45C); r[15] = *(u32 *)(player + 0x10C);
        r[16] = *(u32 *)(player + 0x40C); r[17] = *(u32 *)(player + 0x490); r[18] = *(u8 *)(player + 0x460) | *(u8 *)(player + 0x458) << 8 | *(u8 *)(player + 0x494) << 16; r[19] = *(u32 *)(player + 0x514);
    }
    (*(u32(__stdcall **)(void *, void *, u32, u32 *, void *))0x54F474)(tf, r, sizeof r, &i, 0);
}
#endif

/* before each tick, in place of the game's reading of the queue */
void coop_tick(void)
{
    u8 *player = *(u8 **)(MANAGER + 0x4FC);
    u32 x;

#ifdef TRACE
    if (on()) trace(player);
    if (on() && player && *(u32 *)player != 0x4BC690 && *(u32 *)(MANAGER + 0x490) > 700 && *(u32 *)(MANAGER + 0x510) == 6) *(u32 *)(MANAGER + 0x490) = 700;
#endif
    if (!LOCAL)
        CLOCK = ((u32(__thiscall *)(void *))0x48CEF0)(player);
    else if (on()) {
        CLOCK = last + 4;
        *(u32 *)(GAME + 0x494) = CLOCK * 10;
    }
    last = CLOCK;
    if (on()) { /* the random numbers: from the battle's seed, the turn and the clock */
        x = *(u32 *)0x520814 + turn * 0x9E3779B9u + last * 0x85EBCA6Bu;
        x = (x ^ x >> 16) * 0x85EBCA6Bu;
        x = (x ^ x >> 13) * 0xC2B2AE35u;
        *(u32 *)0x4DB8DC = x ^ x >> 16;
    }
}

/* a turn begins */
void coop_turn(void) { CLOCK = last = 0; turn++; }

u32 coop_time(void) { return on() ? CLOCK * 10 : (*(u32(__stdcall **)(void))0x54F654)(); }

u32 coop_now(void) { return on() ? CLOCK : ((u32(__cdecl *)(void))0x481140)(); }

/* the game leaves parts of new objects (a computer player's too) as the heap had them: other rubbish in each copy */
void *coop_new(u32 size)
{
    u8 *p = ((void *(__cdecl *)(u32, u32))0x4AF2F0)(size, 1), *q = p;

    if (p && on())
        while (size--)
            *q++ = 0;
    return p;
}
