# UAV Tracking AI

**Real-Time UAV Detection and Tracking System**

An AI-powered computer vision project designed to detect and track unmanned aerial vehicles (UAVs) in video streams. The system uses YOLOv8 for object detection and integrates tracking and alert functionality to support real-time aerial surveillance.

Developed for AWS BuildVerse 2026 at Utkrist, Tulas Institute.

---

## Project Overview

Unmanned aerial vehicles are increasingly used in applications such as surveillance, monitoring, and inspection. Detecting and tracking UAVs in video streams can help improve situational awareness and support automated monitoring systems.

UAV Tracking AI is a computer vision-based project that processes video input, detects UAVs, and tracks their movement. It also includes an alert system for notifying users about detected activity.

## Features

- **AI-powered detection:** Uses YOLOv8 for UAV detection.
- **Real-time tracking:** Tracks detected objects across video frames.
- **Video processing:** Supports UAV detection and tracking using video input.
- **Alert system:** Includes Telegram-based notifications.
- **Visual interface:** Provides a user interface for interacting with the tracking system.
- **Python implementation:** Built using Python and computer vision technologies.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| YOLOv8 | Object detection |
| OpenCV | Video processing and computer vision |
| PyTorch | Deep learning model execution |
| Telegram Bot API | Alert notifications |

## Project Structure

```text
UAV-Tracking-AI/
│
├── app.py
├── main
