import platform
import psutil


def health_check():
    return {
        "status": "healthy",
        "python_version": platform.python_version(),
        "memory_available_mb": round(psutil.virtual_memory().available / (1024 * 1024)),
        "cpu_count": psutil.cpu_count(),
    }