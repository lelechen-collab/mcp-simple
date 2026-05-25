import pandas as pd
import requests
import io
import sys
import re
import json
import shutil
import pickle
import time
from datetime import datetime, timedelta, date
from typing import List, Tuple, Dict, Set, Optional, Union

from utils.logger import logger

DTFORMATE = rf"%Y-%m-%d %H:%M:%S"

pd.set_option("display.max_rows", 200)
