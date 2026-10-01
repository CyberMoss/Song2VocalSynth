"""Use pinned local RoFormer files without consulting an online model catalog."""
from pathlib import Path

from scripts._model_utils import CATALOG, verified


def local_separator_class(base):
    class LocalSeparator(base):
        def load_model_data_from_yaml(self, yaml_config_filename):
            data = super().load_model_data_from_yaml(yaml_config_filename)
            if Path(yaml_config_filename).name == CATALOG["separation"]["config_filename"]:
                # Translate the author's chunk size to audio-separator's frame-count schema.
                hop = int(data["model"]["stft_hop_length"])
                chunk = int(data["inference"]["chunk_size"])
                data["audio"] = {"sample_rate": int(data["model"]["sample_rate"]), "hop_length": hop}
                data["inference"]["dim_t"] = chunk // hop + 1
            return data

        def download_model_files(self, model_filename):
            directory = Path(self.model_file_dir)
            if model_filename == CATALOG["separation"]["model_filename"]:
                profile = CATALOG["separation"]
                config_name = profile["config_filename"]
                friendly = profile["name"]
            elif model_filename == "model_bs_roformer_ep_317_sdr_12.9755.ckpt":
                profile = CATALOG["separation_legacy"]
                config_name = "model_bs_roformer_ep_317_sdr_12.9755.yaml"
                friendly = "BS-RoFormer Viperx-1297 (user supplied)"
            else:
                raise ValueError("This release only loads reviewed local separation models.")
            if not verified(directory, profile["files"]):
                raise RuntimeError("分离模型校验失败，请在首页重新准备模型；不会在歌曲处理时下载。")
            return model_filename, "MDXC", friendly, str(directory / model_filename), str(directory / config_name)

    return LocalSeparator
