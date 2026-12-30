"""Private lobby server for Hogs of War HD network games ([Network] Server=address in hogs.ini).

Frames, both ways: u16 size, u8 type, body (size counts the type). The layout follows net.c of the mod.
Only this computer, the home network and a private VPN (100.64.0.0/10, for example Tailscale) may connect.
Usage: hogs-server.py [port] [pid]    with a pid the server ends when that process has ended (macOS and Linux)
"""
import asyncio, ipaddress, os, socket, struct, sys, time

HELLO, LIST, CREATE, JOIN, LEAVE, SEND, SET_ROOM, SET_PLAYER, PING = range(1, 10)
(WELCOME, ROOMS, JOINED, PLAYER_JOINED, PLAYER_LEFT, DATA, ROOM_CHANGED, PLAYER_DATA, OK, FAILED,
 PONG) = range(0x81, 0x8C)
PROTOCOL, PORT, CLOSED, MAX_FRAME, SILENT, MAX_CLIENTS = 1, 47800, 1, 4096, 15, 16
NETS = [ipaddress.ip_network(n) for n in
        ('127.0.0.0/8', '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '100.64.0.0/10')]
clients, rooms, next_id = {}, {}, 0x100


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def s8(b):
    return bytes([len(b)]) + b


class Bad(Exception):
    pass


class Fields:
    def __init__(self, b):
        self.b, self.i = b, 0

    def take(self, n):
        if self.i + n > len(self.b):
            raise Bad('short frame')
        self.i += n
        return self.b[self.i - n:self.i]

    def num(self, n):
        return int.from_bytes(self.take(n), 'little')

    def s8(self):
        return self.take(self.num(1))


class Room:
    def __init__(self, id, compat, limit, flags, name, desc):
        self.id, self.compat, self.limit, self.flags, self.name, self.desc = id, compat, limit, flags, name, desc
        self.players = []

    def tell(self, type, body, but=None):
        for p in list(self.players):
            if p is not but:
                p.send(type, body)


class Client:
    def __init__(self, id, compat, writer):
        self.id, self.compat, self.w = id, compat, writer
        self.room, self.name, self.data, self.heard = None, b'', b'', time.monotonic()

    def send(self, type, body=b''):
        if self.w.transport.get_write_buffer_size() > 1 << 20:
            self.w.transport.abort()  # reads nothing any more
        else:
            self.w.write(struct.pack('<HB', len(body) + 1, type) + body)

    def packed(self):
        return struct.pack('<I', self.id) + s8(self.name) + struct.pack('<H', len(self.data)) + self.data

    def enter(self, room):
        self.data, self.room = b'', room
        room.tell(PLAYER_JOINED, self.packed())
        room.players.append(self)  # the order is the players' numbers in the battle: the same for all
        self.send(JOINED, struct.pack('<IIBB', room.id, self.id, room.flags, room.limit) + s8(room.name) +
                  struct.pack('<H', len(room.desc)) + room.desc + bytes([len(room.players)]) +
                  b''.join(p.packed() for p in room.players))
        log('%s (%X) in room %d, players %d' % (self.name.decode('latin1'), self.id, room.id, len(room.players)))

    def leave(self):
        room, self.room = self.room, None
        if not room:
            return
        room.players.remove(self)
        room.tell(PLAYER_LEFT, struct.pack('<I', self.id))
        log('%s (%X) left room %d' % (self.name.decode('latin1'), self.id, room.id))
        if not room.players:
            del rooms[room.id]

    def frame(self, type, f):
        global next_id
        room = self.room
        if type == PING:
            self.send(PONG, f.take(4))
        elif type == LIST:
            seen = [r for r in rooms.values() if r.compat == self.compat][:16]
            self.send(ROOMS, struct.pack('<BH', 0, len(seen)) + b''.join(
                struct.pack('<IIBBB', r.id, r.compat, r.flags, len(r.players), r.limit) + s8(r.name) + s8(b'') +
                struct.pack('<H', 0) for r in seen))
        elif type == CREATE:
            limit, flags, name = f.num(1), f.num(1), f.s8()[:63]
            desc, player = f.take(f.num(2))[:200], f.s8()[:15]
            self.leave()
            self.name = player
            next_id += 1
            rooms[next_id] = Room(next_id, self.compat, min(max(limit, 1), 4), flags, name, desc)
            self.enter(rooms[next_id])
        elif type == JOIN:
            r, player = rooms.get(f.num(4)), f.s8()[:15]
            if r is None or r is room or r.compat != self.compat or r.flags & CLOSED or len(r.players) >= r.limit:
                self.send(FAILED, bytes([JOIN, 1 if r is None else 2]))
                return
            self.leave()
            self.name = player
            self.enter(r)
        elif type == LEAVE:
            self.leave()
        elif type == SEND and room:
            to, data = f.num(4), f.b[f.i:]
            body = struct.pack('<II', self.id, to) + data
            for p in list(room.players):
                if p is not self and to in (0, p.id):
                    p.send(DATA, body)
        elif type == SET_ROOM and room:
            if room.players[0] is self:  # the host
                room.flags, room.limit = f.num(1), min(max(f.num(1), 1), 4)
                room.tell(ROOM_CHANGED, struct.pack('<BBH', room.flags, room.limit, 0), self)
        elif type == SET_PLAYER and room:
            self.data = f.take(f.num(2))
            room.tell(PLAYER_DATA, struct.pack('<IH', self.id, len(self.data)) + self.data, self)


async def read_frame(r):
    size, = struct.unpack('<H', await r.readexactly(2))
    if not 1 <= size <= MAX_FRAME:
        raise Bad('frame of %d bytes' % size)
    b = await r.readexactly(size)
    return b[0], Fields(b[1:])


async def serve(r, w):
    global next_id
    c, why, ip = None, 'closed', w.get_extra_info('peername')[0]
    try:
        if len(clients) >= MAX_CLIENTS or not any(ipaddress.ip_address(ip) in n for n in NETS):
            raise Bad('not allowed')
        w.get_extra_info('socket').setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        type, f = await asyncio.wait_for(read_frame(r), 5)
        if type != HELLO or f.take(4) != b'HOGS' or f.num(2) != PROTOCOL:
            raise Bad('not the game')
        next_id += 1
        c = clients[next_id] = Client(next_id, f.num(4), w)
        c.send(WELCOME, struct.pack('<HI', PROTOCOL, c.id))
        log('%s connected as %X, compat %X' % (ip, c.id, c.compat))
        while True:
            type, f = await asyncio.wait_for(read_frame(r), SILENT if c.room else 90)
            c.frame(type, f)
    except asyncio.TimeoutError:
        why = 'silent'
    except (Bad, OSError) as e:
        why = str(e)
    except asyncio.IncompleteReadError:
        pass
    finally:
        if c:
            c.leave()
            del clients[c.id]
        log('%s gone: %s' % (ip, why))
        w.close()


async def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = await asyncio.start_server(serve, '0.0.0.0', port)
    log('ready on port', port)
    pid = int(sys.argv[2]) if len(sys.argv) > 2 and os.name == 'posix' else 0  # on Windows os.kill would end it
    while True:
        await asyncio.sleep(2)
        if pid:
            try:
                os.kill(pid, 0)
            except OSError:
                log('the game has ended')
                os._exit(0)


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass
