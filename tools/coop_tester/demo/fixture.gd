extends Node
## Tiny game: every player owns one starter item; the server remembers it by
## fixture identity, not ENet peer ID. No scene or data from another game.
const PREFIX := "COOP_TEST "
const ADDRESS := "127.0.0.1"
var role := ""
var identity := ""
var seats := 2
var port := 0
var inject_duplicate := false
var net := ENetMultiplayerPeer.new()
var inventory := {"host": 1}      # The host's authoritative game state.
var replica := {}                 # Each client's local copy.
var identities := {}              # Live ENet peer ID -> player ID.
var acknowledgements := {}
var phase := "initial"
var retiring := false
var finished := false


func emit(event: String, fields: Dictionary = {}) -> void:
	fields["event"] = event
	print(PREFIX + JSON.stringify(fields))


func fail(reason: String) -> void:
	if not finished:
		finished = true
		emit("error", {"reason": reason})
		get_tree().quit(2)


func _ready() -> void:
	var opts := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=", true, 1)
		if pair.size() == 2:
			opts[pair[0]] = pair[1]
	role = opts.get("role", "")
	identity = opts.get("player", "")
	seats = int(opts.get("players", "2"))
	port = int(opts.get("port", "0"))
	inject_duplicate = opts.get("fault", "") == "duplicate"
	if seats < 2 or seats > 4:
		fail("fixture supports 2 to 4 players including host")
		return
	var result := FAILED
	if role == "host":
		multiplayer.peer_disconnected.connect(_peer_left)
		net.set_bind_ip(ADDRESS)
		result = net.create_server(port, seats - 1)
	elif role == "client" and identity != "" and port > 0:
		multiplayer.connected_to_server.connect(_connected)
		multiplayer.connection_failed.connect(func(): fail("connection failed"))
		multiplayer.server_disconnected.connect(_disconnected)
		result = net.create_client(ADDRESS, port)
	if result != OK:
		fail("failed to start " + role + ": " + error_string(result))
		return
	multiplayer.multiplayer_peer = net
	if role == "host":
		emit("ready", {"port": net.host.get_local_port()})


func _connected() -> void:
	register_player.rpc_id(1, identity)


@rpc("any_peer", "call_remote", "reliable")
func register_player(player: String) -> void:
	if role != "host":
		return
	var peer := multiplayer.get_remote_sender_id()
	var allowed := []
	for i in range(1, seats):
		allowed.append("p%d" % i)
	if not allowed.has(player) or identities.has(peer) or identities.values().has(player):
		fail("invalid or duplicated live player identity")
		return
	if not inventory.has(player):
		inventory[player] = 1
	elif player == "p1" and inject_duplicate:
		inventory[player] += 1   # Negative control: incorrectly grant another starter item.
	identities[peer] = player
	emit("joined", {"player": player, "peer": peer})
	if identities.size() == seats - 1:
		acknowledgements.clear()
		emit("snapshot", {"phase": phase, "state": inventory})
		for id in identities:
			apply_snapshot.rpc_id(id, phase, inventory)


@rpc("authority", "call_remote", "reliable")
func apply_snapshot(which: String, state: Dictionary) -> void:
	replica = state.duplicate(true)
	emit("snapshot", {"phase": which, "state": replica})
	acknowledge.rpc_id(1, which)


@rpc("any_peer", "call_remote", "reliable")
func acknowledge(which: String) -> void:
	if role != "host" or which != phase:
		return
	var peer := multiplayer.get_remote_sender_id()
	if not identities.has(peer) or acknowledgements.has(peer):
		fail("acknowledgement from unexpected peer")
		return
	acknowledgements[peer] = true
	if acknowledgements.size() != seats - 1:
		return
	if phase == "initial":
		for id in identities:
			if identities[id] == "p1":
				retire.rpc_id(id)
	else:
		finished = true
		emit("complete")


@rpc("authority", "call_remote", "reliable")
func retire() -> void:
	retiring = true
	net.get_peer(1).peer_disconnect_later()


func _disconnected() -> void:
	if not retiring:
		fail("unexpected server disconnection")
		return
	emit("retired", {"player": identity})
	get_tree().quit()


func _peer_left(peer: int) -> void:
	if finished:
		return
	var player: String = identities.get(peer, "")
	if player != "p1" or phase != "initial":
		fail("unexpected peer disconnection")
		return
	identities.erase(peer)
	phase = "reconnected"
	emit("departed", {"player": player, "peer": peer})
