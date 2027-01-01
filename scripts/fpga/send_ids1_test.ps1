$BoardIP = "192.168.1.10"
$Port = 7

$client = [System.Net.Sockets.TcpClient]::new()
$client.Connect($BoardIP, $Port)
$stream = $client.GetStream()

try {
    for ($i = 0; $i -lt 10; $i++) {
        $record = New-Object byte[] 32

        # IDS1 magic
        $record[0] = 0x49
        $record[1] = 0x44
        $record[2] = 0x53
        $record[3] = 0x31

        # Version 1, record size 32
        $record[4] = 1
        $record[5] = 32

        # Timestamp in microseconds (uint64 big-endian)
         $timestamp = [UInt64](1767200000000000 + ($i * 100000))
         for ($j = 0; $j -lt 8; $j++) {
            $record[13 - $j] = [byte](($timestamp -shr ($j * 8)) -band 0xFF)
        }

        # Packet length
        $packetLength = [UInt16](100 + ($i * 20))
        $record[14] = [byte](($packetLength -shr 8) -band 0xFF)
        $record[15] = [byte]($packetLength -band 0xFF)

        # Header length = 40
        $record[16] = 0
        $record[17] = 40

        # TTL and protocol (TCP)
        $record[18] = 64
        $record[19] = 6

        # Source port 12345
        $record[20] = 0x30
        $record[21] = 0x39

        # Destination port 80 (HTTP)
        $record[22] = 0
        $record[23] = 80

        # TCP flags: ACK
        $record[24] = 0
        $record[25] = 0x10

        $stream.Write($record, 0, 32)
    }

    $stream.Flush()
    Write-Host "Sent 10 IDS1 records (320 bytes) to $BoardIP`:$Port"
}
finally {
    $client.Close()
}
