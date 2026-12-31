Buat di EMQX: user node1, node2, bridge, operator (password berbeda).
node1    : publish .../node1/telemetry, status, online ; subscribe .../node1/cmd, ack
node2    : hanya topik greenhouse/sawi/node2/#
bridge   : subscribe .../node1/telemetry, status, online ; publish .../node1/ack
operator : publish .../node1/cmd ; subscribe .../node1/status
Terakhir: aturan All Users, deny publish dan subscribe pada topik #
Awalan "..." = greenhouse/sawi