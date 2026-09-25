# Architecture of Schaumburg Visualizer
The visualizer program generates a render pipeline that moves data from a set of sources, serializes, processes, and then renders it. This requires routing data that can come in many different sizes, so we needed to make a system that routed data agnostic, while still providing typing for single modules. What this means it that the system on a large level won't know what the data that is moving through its system looks like, but on the small module level it will have guarantees about the shape of its data to keep scope.

## Publisher Subscriber Model
To achieve this I took heavy inspiration on the ROS system of messaging, where node's do not interact with each other directly, but instead through a topic which a publisher will send data to and a subscriber will read data from.

```mermaid
flowchart TD
  A[Node A] --> |publish data| B{topic}
  B -->|Subscribed to topic| C[Node B]
```
The benefit of this approach is twofold, one a publisher does not need to know explicitly the type it is pushing to a topic, if a subscriber is able to parse it, which decouples the typing from the messaging system. The other benefit is allowing for several publisher and subscribers to a single topic. For instance, we might want both a Spatial View of the object's orientation, but also we might want it graphed at the same time, with this system we only need to point our renderer's to the topic and no extra logic is needed.

```mermaid
flowchart TD
  A[Node A] --> B{/orientation}
  B --> C[Spatial View]
  B --> D[Series View]
```

### Broker, Publisher, Subscriber
To implement the messaging system I am using 3 key objects. The first two are a Subscription and Publisher class that hold information about the topic they publish and read data from and also the callback functions to make on data retrieval. The most important is the singleton class **Broker**, which links the topics altogether. It works by keeping a map of the publishers to a given topic and map of the subscribers, when a publisher calls its .publish() command it triggers the broker to send that publish message to all the subscribers on that topic.

All of these systems come together to create a network where subscribers and publishers can push arbitrary messages to one another without broker having to know explicitly the type of data.

## Nodes
Now that the messaging system is laid out, let's go over the actual modules that get used in the program. The parent class of all the subsystems in the render pipeline is called **Node** which integrate the Subscription and Publisher class so Nodes can communicate to one another. The base idea of any node is that it will take input data perform an operation and then publish its results. Being more specific the Node subclasses can be split into 4 key sections, that match the 4 sections in a config yaml.

### Sources
The first type of node that the system interacts with is a source node. These nodes forward data from some base source. The CsvDataSource class, for example, reads lines from a CSV and publish a row as the generic message RawEntry, but other source could be reading live data or a camera recording. To facillitate this they not only inherit the Node base class for communication but also implement the protocol **DataSource**. Which requires the node to have an async function called start().

This is done so multiple sources are able to provide data without blocking, and so that we can find DataSource Node's via introspection. The general base class isn't a perfect fit for DataSources they have to fake implement the function handle_messages() that is required for all Node functions. However, since DataSources create their own data they never subscribe to a Node, only publish.

I decided that the awkwardness of a source node is an okay sacrifice for the convenience it provides to all the other nodes.

### Loaders
Sources also always produce a single type of message called a RawEntry, but that isn't very useful for many of the node's upstream, so the next step is for Loader Nodes to subscribe to the Source Nodes to serialize the data for processing.

The Loader nodes are fairly straight forward, they only subscribe to one topic and they turn RawEntry data into a serialized dataclass. Looking at the CsvDataSource again, they turn a row of data into for example a Position sample.

### Filters
Before a user send the data to be rendered they may want to transform it in some way. For example, if a sensor's reading aren't in the same frame as the visualizer they may want to correct it with a matrix transformation. Or if a view needs a set of data sent all at the same time they may want to use a sync node. Filters provide will subscribe to loaders or even other filters and perform their type of transformation to the data. A user does not need to use filter nodes and can instead directly pass loaders into views, but the flexibility provided is a benefit to the system as a whole.

### Views
Finally, these are the sinks of the render DAG. Their callbacks render data to the screen.


# Config Builder
Then from these node structures the config builder takes the yaml file and constructs nodes of the 4 sub types and will wire the nodes together accordingly. The end result is a render pipeline that can move any type of data downstream to a view, providing a lot of control on how to display and manage data.
