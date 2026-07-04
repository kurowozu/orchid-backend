import asyncio
import json
import random
from datetime import datetime
import aiomqtt

async def listen_commands(client):
    try:
        await client.subscribe("orchid/actuator/#")
        async for message in client.messages:
            try:
                topic = str(message.topic)
                payload = json.loads(message.payload.decode())
                device = topic.split("/")[-1]
                state = "BẬT 🟢" if payload.get("state") else "TẮT 🔴"
                print(f"\n⚙️ [MẠCH ESP32] Nhận lệnh {state} cho thiết bị: {device.upper()}!\n")
            except Exception:
                pass
    except Exception as e:
        print(f"Lỗi Listener: {e}")

async def simulate():
    print("🌿 Khởi động Tool giả lập mạch ESP32...")
    try:
        # Kết nối tới Mosquitto MQTT trên localhost
        async with aiomqtt.Client("localhost") as client:
            print("✅ Đã kết nối tới trạm phát sóng MQTT!")
            
            # Khởi chạy luồng lắng nghe lệnh song song
            asyncio.create_task(listen_commands(client))
            
            print("Đang bắn dữ liệu giả lập mỗi 5 giây...\n")
            while True:
                # Sinh dữ liệu ngẫu nhiên giống thật
                temp = round(random.uniform(22.0, 32.0), 1)
                hum = round(random.uniform(60.0, 90.0), 1)
                light = random.randint(800, 2000)
                soil = round(random.uniform(40.0, 80.0), 1)
                
                payload = {
                    "device_id": "sim_esp32_01",
                    "temperature": temp,
                    "humidity": hum,
                    "light": light,
                    "soil_moisture": soil,
                    "timestamp": datetime.utcnow().isoformat() + "Z"
                }
                
                # Gửi lên MQTT (Topic phải khớp với cấu hình Backend)
                await client.publish("orchid/sensor/all", payload=json.dumps(payload))
                print(f"📡 Đã gửi: {temp}°C | {hum}% | 💧 {soil}% | ☀️ {light}lx")
                
                # Đợi 5 giây rồi gửi tiếp
                await asyncio.sleep(5)
    except Exception as e:
        print(f"❌ Lỗi: {e}. Bạn đã bật Mosquitto Broker chưa?")

if __name__ == "__main__":
    # Dành cho Windows để tránh lỗi EventLoop
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(simulate())
