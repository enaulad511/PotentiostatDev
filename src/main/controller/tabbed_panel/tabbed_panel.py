from kivy_garden.matplotlib import FigureCanvasKivyAgg
import matplotlib.pyplot as plt
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
import numpy as np

class PlotWidget(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.figure, self.ax = plt.subplots()
        self.ax.set_xlim(-2, 2)
        self.ax.set_ylim(-2, 2)
        # self.plotfigs = {0: self.ax.scatter([], [], label=f"Cycle {0}")}
        self.plotfigs = {0: self.ax.plot([], [], label=f"Cycle {0}")}
        self.ax.set_title("Real-Time Data Plot")
        self.ax.set_xlabel("X-axis")
        self.ax.set_ylabel("Y-axis")
        self.ax.legend()
        self.widget = FigureCanvasKivyAgg(self.figure)
        self.add_widget(self.widget)

    def clear(self):
        Clock.schedule_once(lambda dt: self._clear(), 0)

    def _clear(self):
        self.ax.clear()
        self.plotfigs.clear()
        self.ax.legend()
        self.widget.draw_idle()

    def update(self, cycle=1, data=[[], []]):
        Clock.schedule_once(lambda dt: self._update(cycle, data), 0)

    def _update(self, cycle, data):
        try:
            if cycle not in self.plotfigs:
                # plot = self.ax.scatter([], [], label=f"Cycle {cycle}")
                plot, = self.ax.plot([], [], label=f"Cycle {cycle}")
                self.plotfigs[cycle] = plot
                self.ax.legend()
            else:
                plot = self.plotfigs[cycle]
            # current_x_data, current_y_data = plot.get_offsets()
            current_x_data, current_y_data = plot.get_data()

            current_x_data = np.array(current_x_data)
            current_y_data = np.array(current_y_data)
            new_x_data = np.concatenate((current_x_data, data[0]))
            new_y_data = np.concatenate((current_y_data, data[1]))
            # plot.set_offsets(new_x_data[1:], new_y_data[1:])
            plot.set_data(new_x_data, new_y_data)

            self.ax.relim()
            self.ax.autoscale_view()

            self.widget.draw_idle()
            print(f"Updated plot for cycle {cycle}.")
        except Exception as e:
            print('here')
            e.with_traceback()
            print(f"Error in update: {e}")

# from kivy_garden.matplotlib import FigureCanvasKivyAgg
# import matplotlib.pyplot as plt
# from kivy.uix.boxlayout import BoxLayout
# from kivy.clock import Clock
# import numpy as np

# class PlotWidget(BoxLayout):
#     def __init__(self, **kwargs):
#         super().__init__(**kwargs)
#         self.figure, self.ax = plt.subplots()
#         self.ax.set_xlim(-2, 2)
#         self.ax.set_ylim(-2, 2)
#         self.dotsize = 10
#         self.plotfigs = {0: self.ax.scatter([], [], label=f"Cycle {0}", s=self.dotsize)}
#         self.ax.set_title("Real-Time Data Plot")
#         self.ax.set_xlabel("X-axis")
#         self.ax.set_ylabel("Y-axis")
#         self.ax.legend()
#         self.widget = FigureCanvasKivyAgg(self.figure)
#         self.add_widget(self.widget)

#     def clear(self):
#         Clock.schedule_once(lambda dt: self._clear(), 0)

#     def _clear(self):
#         self.ax.clear()
#         self.plotfigs.clear()
#         self.ax.set_xlim(-2, 2)  # Reset axis limits
#         self.ax.set_ylim(-2, 2)
#         self.ax.set_title("Real-Time Data Plot")
#         self.ax.set_xlabel("X-axis")
#         self.ax.set_ylabel("Y-axis")
#         self.ax.legend()
#         self.widget.draw_idle()

#     def update(self, cycle=1, data=[[], []]):
#         Clock.schedule_once(lambda dt: self._update(cycle, data), 0)

#     def _update(self, cycle, data):
#         print (cycle, data)
#         try:
#             # if (data == [[0.0, 1.0]] or data == [[0.0, 0.0]]):
#             #     print (5*'\n' + 'HERE IT IS, IT HAS HAPPENED' + 5*'\n')
#             #     print (cycle)
#             if cycle not in self.plotfigs:
#                 plot = self.ax.scatter([], [], label=f"Cycle {cycle}", s=self.dotsize)
#                 self.plotfigs[cycle] = plot
#                 self.ax.legend()
#             else:
#                 plot = self.plotfigs[cycle]

#             current_data = plot.get_offsets()
#             if current_data.size > 0:
#                 current_x_data = current_data[:, 0]
#                 current_y_data = current_data[:, 1]
#             else:
#                 current_x_data = np.array([])
#                 current_y_data = np.array([])

#             new_x_data = np.concatenate((current_x_data, data[0]))
#             new_y_data = np.concatenate((current_y_data, data[1]))
            
#             plot.set_offsets(np.c_[new_x_data, new_y_data])  # Combine into Nx2 array

#             # Adjust axis and refresh
#             all_x_data = np.concatenate([plot.get_offsets()[:, 0] for plot in self.plotfigs.values()])
#             all_y_data = np.concatenate([plot.get_offsets()[:, 1] for plot in self.plotfigs.values()])
#             self.ax.set_xlim(all_x_data.min() - 0.1, all_x_data.max() + 0.1)
#             self.ax.set_ylim(all_y_data.min() - all_y_data.max()*.05, all_y_data.max() + all_y_data.max()*.05)

#             self.widget.draw_idle()
#             print(f"Updated plot for cycle {cycle}.")
#         except Exception as e:
#             print(f"Error in update: {e}")
