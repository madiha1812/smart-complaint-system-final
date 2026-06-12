from ultralytics import YOLO

model = YOLO("yolov8n.pt")

def detect_object(image_path):

    results = model(image_path)

    detected = []

    for r in results:

        for box in r.boxes:

            cls = int(box.cls)

            label = model.names[cls]

            confidence = float(box.conf)

            print(f"{label}: {confidence:.2f}")

            if confidence > 0.25:

                detected.append(label)

    if detected:

        unique_objects = sorted(set(detected))

        return ", ".join(unique_objects), 100

    return "No Object Detected", 0