package main

import (
	"context"
	"fmt"
	"log"
	"time"

	"github.com/valkey-io/valkey-go"
)

func main() {
	ctx := context.Background()

	client, err := valkey.NewClient(valkey.ClientOption{
		InitAddress: []string{"127.0.0.1:6379"},
	})
	if err != nil {
		log.Fatalf("failed to connect: %v", err)
	}
	defer client.Close()

	fmt.Println("=== 1. SET / GET ===")
	err = client.Do(ctx, client.B().Set().Key("name").Value("valkey-playground").Build()).Error()
	if err != nil {
		log.Fatalf("SET failed: %v", err)
	}
	name, err := client.Do(ctx, client.B().Get().Key("name").Build()).ToString()
	if err != nil {
		log.Fatalf("GET failed: %v", err)
	}
	fmt.Printf("name = %s\n\n", name)

	fmt.Println("=== 2. TTL (key expires in 5s) ===")
	err = client.Do(ctx, client.B().Set().Key("temp").Value("i will vanish").Ex(5*time.Second).Build()).Error()
	if err != nil {
		log.Fatalf("SET EX failed: %v", err)
	}
	ttl, err := client.Do(ctx, client.B().Ttl().Key("temp").Build()).AsInt64()
	if err != nil {
		log.Fatalf("TTL failed: %v", err)
	}
	fmt.Printf("temp TTL = %ds\n\n", ttl)

	fmt.Println("=== 3. INCR (counter) ===")
	client.Do(ctx, client.B().Del().Key("counter").Build())
	for i := 0; i < 3; i++ {
		val, _ := client.Do(ctx, client.B().Incr().Key("counter").Build()).AsInt64()
		fmt.Printf("counter = %d\n", val)
	}
	fmt.Println()

	fmt.Println("=== 4. EXISTS / DEL ===")
	exists, _ := client.Do(ctx, client.B().Exists().Key("name").Build()).AsInt64()
	fmt.Printf("name exists = %v\n", exists == 1)
	client.Do(ctx, client.B().Del().Key("name").Build())
	exists, _ = client.Do(ctx, client.B().Exists().Key("name").Build()).AsInt64()
	fmt.Printf("name exists after DEL = %v\n", exists == 1)
}
