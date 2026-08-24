import os
import serial
import math
import numpy as np
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import BlockingOSCUDPServer
import time
import datetime
import sys
import threading
import queue
from pyfirmata2 import Arduino, util

# PyQt6 and pglive imports
from PyQt6.QtWidgets import QApplication
from pglive.sources.data_connector import DataConnector
from pglive.sources.live_plot import LiveLinePlot
from pglive.sources.live_plot_widget import LivePlotWidget

def normalize_data(x):
    """Centers and scales the data."""
    mu = np.mean(x)
    sigma = np.std(x)
    x_normalized = (x - mu) / sigma
    return x_normalized, mu, sigma

def polyfit_normalized(x, y, degree):
    """Performs polynomial fitting with normalized x."""
    x_normalized, mu, sigma = normalize_data(x)
    pf = np.polyfit(x_normalized, y, degree)
    return pf, mu, sigma

def polyval_normalized(pf, x, mu, sigma):
    """Evaluates the polynomial with normalized x."""
    x_normalized = (x - mu) / sigma
    y_predicted = np.polyval(pf, x_normalized)
    return y_predicted

def real_time_polynomial_regression(data_stream_function, sample_rate, polynomial_order, window_length_seconds, plot_connector):
    """Performs real-time polynomial regression on a data stream."""
    reference_pattern = [-1.891, -1.5673, -0.9888, -1.3421, -1.4523, -1.562, -0.9309, -0.9168, -0.9197, -1.052, -0.7426, -0.783, -0.6905,
                         -0.6849, -1.03, -0.7858, -0.5256, -0.3458, -0.2429, -0.2712, -0.4248, -0.4859, -0.3948, -0.3704, -0.0865, -0.0215,
                         0.0272, 0.1099, 0.197, 0.1813, 0.1031, -0.6383, -0.213, 0.1284, 0.5241, 0.1466, 0.3701, 0.4824, 0.4817, 0.4769, 0.5286,
                         0.4508, 0.4985, 0.6932, 0.762, 0.7987, 0.9053, 0.877, 0.986, 1.0313, 0.9506, 1.3854, 1.1918, 1.377, 1.4823, 1.504, 1.5352,
                         1.4578, 1.5638, 1.6052, 1.6565, 2.0524, 1.927, 1.839, 1.7229, 1.7489, 1.6546, 1.9219, 1.7395, 1.9264, 1.9229, 1.9631, 1.7326,
                         1.3513, 1.1242, 0.6717, 1.005, 0.565]

    reference_pattern = np.array(reference_pattern)
    ref_mean = np.mean(reference_pattern)
    ref_diff = [(x - ref_mean) for x in reference_pattern]
    ref_sum_diffsqrd = sum([(x ** 2) for x in ref_diff])

    reference_length = len(reference_pattern)
    corThreshold = 0.8
    threshold = 1.0
    ThreshWindow = []
    window_length_samples = int(window_length_seconds * sample_rate)
    data_buffer = []
    predicted_values = []
    filtered_values = []
    x_count = 0

    while True:
        try:
            newData = data_stream_function()
            data_buffer.append(newData)

            if len(data_buffer) > 1 and len(data_buffer) < window_length_samples:
                window_data = np.array(data_buffer)
                x = np.arange(1, len(data_buffer) + 1)
                pf, mu, sigma = polyfit_normalized(x, window_data, polynomial_order)
                predicted_window = polyval_normalized(pf, x, mu, sigma)
                predicted_values.append(predicted_window[-1])

                residual = data_buffer[-1] - predicted_window[-1]
                filtered_values.append(residual * 10000)
                x_count +=1
                plot_connector.cb_append_data_point(filtered_values[-1], x_count) #Add to plot

                if len(filtered_values) == sample_rate:
                    ThreshWindow.append(np.mean(filtered_values))
                    filtered_values = []
                    if len(ThreshWindow) == reference_length:
                        if all(x < 0 for x in ThreshWindow):
                            ThreshWindow.pop(0)
                        else:
                            window_mean = sum(ThreshWindow) / reference_length
                            window_diff = [(x - window_mean) for x in ThreshWindow]
                            window_sum_diffsqrd = sum([(x ** 2) for x in window_diff])

                            numer = sum([(x * y) for x, y in zip(ref_diff, window_diff)])
                            denomer = math.sqrt(ref_sum_diffsqrd * window_sum_diffsqrd)
                            corr = numer / denomer

                            if corr >= corThreshold and max(ThreshWindow) >= threshold:
                                current_time = time.strftime("%H:%M:%S")
                                print("Activity detected: " + current_time)

                                board.digital[2].write(1) #turns stim on
                                time.sleep(pulseDur) #duration in seconds
                                board.digital[2].write(0) #turns the laser off
                                
                                stimFile = open(closedLoop, 'a')
                                stimFile.write(current_time+'\n')
                                stimFile.close()
                                
                                ThreshWindow = []

                            elif corr >= 0.9 and max(ThreshWindow) >= 0.5:
                                current_time = time.strftime("%H:%M:%S")
                                print("Activity detected: " + current_time)
                                board.digital[2].write(1) #turns stim on
                                time.sleep(pulseDur) #duration in seconds
                                board.digital[2].write(0) #turns the laser off
                                
                                stimFile = open(closedLoop, 'a')
                                stimFile.write(current_time+'\n')
                                stimFile.close()
                                ThreshWindow = []
                            else:
                                ThreshWindow.pop(0)
            elif len(data_buffer) >= window_length_samples:
                data_buffer = data_buffer[-data_overlap:]

        except Exception as e:
            print(f"Error: {e}")
            break
        time.sleep(0.001)

def handle_photometry_signal(address, *args):
    try:
        data_stream = args[0]
        shared_data_queue.put(data_stream)
    except Exception as e:
        print(f"Error processing signal: {e}")

def data_stream_function():
    return shared_data_queue.get()

def run_osc_server():
    dispatcher = Dispatcher()
    dispatcher.map("/photometry/signal", handle_photometry_signal)
    ip = "127.0.0.1"
    port = 5005
    server = BlockingOSCUDPServer((ip, port), dispatcher)
    print(f"OSC server running on {ip}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Server stopped.")

def run_regression(plot_connector):
    real_time_polynomial_regression(data_stream_function, sample_rate, polynomial_order, window_length_seconds, plot_connector)

if __name__ == "__main__":
    todayDate = time.strftime("%b%d%y")
    animalID = str(input("Input animal ID: "))
    closedLoop = animalID + '_closedLoop_' + todayDate + '.txt'
    try:
        stimFile = open(closedLoop, 'r')
        print('ClosedLoop file already exists')
    except:
        stimFile = open(closedLoop, 'w')
        stimFile.write(time.strftime("%b %d %y") + '\n' + '\n')
        stimFile.write('Activity detected' + '\n')
        stimFile.close()
    try:
        comPort = 'COM6'
        print("Establishing board connection...")
        print("Connecting to "+comPort)
        board = Arduino(comPort)
        print("Connection established")
       
    except:
        print("Connection Failed: Check com serial label in script.")

    iterator = util.Iterator(board)
    iterator.start()

    pulseDur = float(input("\nEnter stimulation duration(s) in sec: "))     
    sample_rate = 32
    polynomial_order = 5
    window_length_seconds = 600
    data_overlap = 60 * 32
    shared_data_queue = queue.Queue()

    # PyQt6 and pglive setup
    app = QApplication(sys.argv)
    plot_widget = LivePlotWidget(title="Filtered Values")
    plot_curve = LiveLinePlot()
    plot_widget.addItem(plot_curve)
    plot_connector = DataConnector(plot_curve, max_points=1000, update_rate=sample_rate) #Adjust max points as needed.
    
    try:
        osc_thread = threading.Thread(target=run_osc_server)
        osc_thread.start()
        regression_thread = threading.Thread(target=run_regression, args=(plot_connector,))
        regression_thread.start()

        plot_widget.show()
        app.exec()

    except Exception as e:
        print(f"Error: {e}")
