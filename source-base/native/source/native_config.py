"""Firehose course deployment configuration. CAT-SOOP engine is unmodified."""
import os

cs_data_root = os.environ["FIREHOSE_DATA_PATH"]
cs_url_root = os.environ["FIREHOSE_ORIGIN"]
cs_default_course = "fall26"
cs_auth_required = False
cs_debug_log_location = None
cs_base_color = "#0350ba"
cs_light_color = "#629ced"
