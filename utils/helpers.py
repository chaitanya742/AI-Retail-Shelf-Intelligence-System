from datetime import datetime

def format_date(iso_str):
    """
    Formats ISO string to human-readable date.
    """
    if not iso_str:
        return "N/A"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return iso_str
