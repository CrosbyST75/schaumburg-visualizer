from collections import defaultdict


class Node:
    def __init__(self):
        # Store graph
        self.topic_graph = defaultdict()
        pass

    def create_publisher(self, topic : str, in_types, out_types):...
    def create_subscriber(self, topic : str, in_types, callback):...

    def _resolve_topic(self, topic_name):
        topic_list = topic_name.split(".")
        for topic in topic_list:
            # Return false if topic not preset

