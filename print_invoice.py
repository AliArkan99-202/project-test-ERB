import win32print
import win32ui

def print_text(text):
    printer_name = win32print.GetDefaultPrinter()
    hPrinter = win32print.OpenPrinter(printer_name)
    try:
        hDC = win32ui.CreateDC()
        hDC.CreatePrinterDC(printer_name)
        hDC.StartDoc("فاتورة المكوى الذهبي")
        hDC.StartPage()

        font = win32ui.CreateFont({
            "name": "Courier New",
            "height": 20,
            "weight": 400,
        })
        hDC.SelectObject(font)

        y = 0
        for line in text.split('\n'):
            hDC.TextOut(0, y, line)
            y += 20

        hDC.EndPage()
        hDC.EndDoc()
        hDC.DeleteDC()
    finally:
        win32print.ClosePrinter(hPrinter)
