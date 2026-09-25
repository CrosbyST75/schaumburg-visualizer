from .timeparsers import TimeParser, SecondAndNanoParser, ISOTimeParser, NanoParser

def create_timestamp_parser(type : str) -> TimeParser:
    match type:
        case "ns": return SecondAndNanoParser()
        case "iso": return ISOTimeParser()
        case "epoch_ns": return NanoParser()
        case _: raise NotImplementedError(f"{type}: Does not create a time parser.")
        
