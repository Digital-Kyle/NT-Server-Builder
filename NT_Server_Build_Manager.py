import os
import shutil
import subprocess
import tkinter as tk
from tkinter import messagebox, filedialog
import re

class NTServerBuildManager:
    def __init__(self):
        self.unity_build_path = r""
        self.docker_dir = r"D:\My_Games\NightmareTag\Server\NT_Server_Docker"
        self.docker_build_dir = os.path.join(self.docker_dir, "NT_GroundedServer")
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.dockerfile_path = os.path.join(self.script_dir, "NT_GroundedServer_DockerFile")
        self.entrypoint_src = os.path.join(self.script_dir, "entrypoint.sh")
        self.image_name = "nt-grounded-server"
        self.docker_hub_repo = "digitalkyle/nt-grounded-server"
        self.use_latest = False
        self.extracted_version = "unknown"

    def set_unity_build_path(self, path):
        self.unity_build_path = path
        self.update_version_from_path()

    def update_version_from_path(self):
        if self.unity_build_path:
            folder_name = os.path.basename(self.unity_build_path)
            match = re.search(r'NT_GroundedServer_([\d.]+)$', folder_name)
            if match:
                self.extracted_version = match.group(1)
            else:
                self.extracted_version = "unknown"
                print(f"Warning: Could not extract version from folder name: {folder_name}")
        else:
            self.extracted_version = "unknown"
            print("Warning: Unity build path not set")

    @property
    def version(self):
        if self.use_latest:
            return "latest"
        elif self.extracted_version != "unknown":
            return self.extracted_version
        else:
            return "unknown"  # Fallback to "unknown" if version couldn't be extracted

    def copy_unity_build(self):
        if not self.unity_build_path:
            raise ValueError("Unity build path not set")
        # Check if docker_build_dir exists and is not empty
        if os.path.exists(self.docker_build_dir) and os.listdir(self.docker_build_dir):
            # Delete everything inside docker_build_dir
            for item in os.listdir(self.docker_build_dir):
                item_path = os.path.join(self.docker_build_dir, item)
                if os.path.isfile(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
            print(f"Cleaned up existing contents in {self.docker_build_dir}")
        else:
            # Create the directory if it doesn't exist
            os.makedirs(self.docker_build_dir, exist_ok=True)
            print(f"Created {self.docker_build_dir}")
        # Check for the required file in the unity build path
        x86_64_files = [f for f in os.listdir(self.unity_build_path) if f.endswith('.x86_64')]
        if not x86_64_files:
            raise FileNotFoundError(f"No .x86_64 file found in the Unity build directory")
    
        def ignore_donotship(dir, files):
            return [f for f in files if f.endswith("_DoNotShip") or f in ["libdecor-cairo.so", "libdecor-0.so.0"]]
    
        shutil.copytree(self.unity_build_path, self.docker_build_dir, 
                    dirs_exist_ok=True, ignore=ignore_donotship)
        # Find and rename the .x86_64 file if necessary
        x86_64_files = [f for f in os.listdir(self.docker_build_dir) if f.endswith('.x86_64')]
        if x86_64_files:
            current_name = x86_64_files[0]
            if current_name != "NT_GroundedServer.x86_64":
                os.rename(os.path.join(self.docker_build_dir, current_name),
                          os.path.join(self.docker_build_dir, "NT_GroundedServer.x86_64"))
                print(f"Renamed {current_name} to NT_GroundedServer.x86_64")
        else:
            print("Warning: No .x86_64 file found in the Docker build directory")
        if os.path.isfile(self.entrypoint_src):
            shutil.copy2(self.entrypoint_src, os.path.join(self.docker_dir, "entrypoint.sh"))
        return "Unity build files copied successfully."

    def build_docker_image(self):
        if not self.unity_build_path:
            raise ValueError("Unity build path not set")
        if not os.path.isfile(self.dockerfile_path):
            raise FileNotFoundError(f"Dockerfile not found: {self.dockerfile_path}")
        if not os.path.isfile(self.entrypoint_src):
            raise FileNotFoundError(f"entrypoint.sh not found: {self.entrypoint_src}")
        shutil.copy2(self.entrypoint_src, os.path.join(self.docker_dir, "entrypoint.sh"))
        cmd = [
            "docker",
            "build",
            "--no-cache",
            "-t",
            f"{self.image_name}:{self.version}",
            "-f",
            self.dockerfile_path,
            self.docker_dir,
        ]
        try:
            subprocess.run(cmd, check=True)
            return f"Docker image built successfully with tag: {self.version}"
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Docker build failed: {e}")

    def push_docker_image(self):
        cmds = [
            f"docker tag {self.image_name}:{self.version} {self.docker_hub_repo}:{self.version}",
            f"docker push {self.docker_hub_repo}:{self.version}"
        ]
        if self.version == "latest":
            cmds.extend([
                f"docker tag {self.image_name}:latest {self.docker_hub_repo}:latest",
                f"docker push {self.docker_hub_repo}:latest"
            ])
        try:
            for cmd in cmds:
                subprocess.run(cmd, check=True, shell=True)
            return f"Docker image pushed successfully with tag: {self.version}"
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Docker push failed: {e}")

    def pull_docker_image(self, specific_version=None):
        version_to_pull = specific_version or self.version
        cmd = f"docker pull {self.docker_hub_repo}:{version_to_pull}"
        try:
            subprocess.run(cmd, check=True, shell=True)
            return f"Docker image pulled successfully with tag: {version_to_pull}"
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Docker pull failed: {e}")

class Application(tk.Frame):
    def __init__(self, master=None):
        super().__init__(master)
        self.master = master
        self.manager = NTServerBuildManager()
        self.pack()
        self.create_widgets()

    def create_widgets(self):
        self.select_path_button = tk.Button(self)
        self.select_path_button["text"] = "Select Unity Build Path"
        self.select_path_button["command"] = self.select_path
        self.select_path_button.pack(pady=5)

        self.version_frame = tk.Frame(self)
        self.version_frame.pack(pady=5)

        self.version_label = tk.Label(self.version_frame, text="Version:")
        self.version_label.pack(side=tk.LEFT)

        self.version_display = tk.Label(self.version_frame, text="Not set")
        self.version_display.pack(side=tk.LEFT, padx=(5, 20))

        self.latest_var = tk.BooleanVar()
        self.latest_check = tk.Checkbutton(
            self.version_frame, 
            text="Use Latest", 
            variable=self.latest_var, 
            command=self.toggle_latest
        )
        self.latest_check.pack(side=tk.LEFT)

        self.copy_button = tk.Button(self)
        self.copy_button["text"] = "Copy Unity Build"
        self.copy_button["command"] = self.copy_unity_build
        self.copy_button.pack(pady=5)

        self.build_button = tk.Button(self)
        self.build_button["text"] = "Build Docker Image"
        self.build_button["command"] = self.build_docker_image
        self.build_button.pack(pady=5)

        self.push_button = tk.Button(self)
        self.push_button["text"] = "Push Docker Image"
        self.push_button["command"] = self.push_docker_image
        self.push_button.pack(pady=5)

        self.pull_frame = tk.Frame(self)
        self.pull_frame.pack(pady=5)

        self.pull_version_label = tk.Label(self.pull_frame, text="Version to pull:")
        self.pull_version_label.pack(side=tk.LEFT)

        self.pull_version_entry = tk.Entry(self.pull_frame, width=10)
        self.pull_version_entry.pack(side=tk.LEFT, padx=(5, 5))

        self.pull_button = tk.Button(self.pull_frame, text="Pull Docker Image", command=self.pull_docker_image)
        self.pull_button.pack(side=tk.LEFT)

        self.quit = tk.Button(self, text="QUIT", fg="red",
                              command=self.master.destroy)
        self.quit.pack(pady=5)

    def select_path(self):
        default_dir = r"D:\My_Games\NightmareTag\Builds_(Server)"
        self.manager.set_unity_build_path(filedialog.askdirectory(initialdir=default_dir))
        self.update_version_display()
        #messagebox.showinfo("Path Selected", f"Selected path: {self.manager.unity_build_path}")

    def update_version_display(self):
        version = self.manager.version
        self.version_display.config(text=version)

    def toggle_latest(self):
        self.manager.use_latest = self.latest_var.get()
        self.update_version_display()

    def copy_unity_build(self):
        try:
            result = self.manager.copy_unity_build()
            messagebox.showinfo("Success", result)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def build_docker_image(self):
        try:
            result = self.manager.build_docker_image()
            messagebox.showinfo("Success", result)
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except RuntimeError as e:
            messagebox.showerror("Docker Build Error", str(e))
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"An unexpected error occurred: {str(e)}")

    def push_docker_image(self):
        try:
            result = self.manager.push_docker_image()
            messagebox.showinfo("Success", result)
        except RuntimeError as e:
            messagebox.showerror("Docker Push Error", str(e))
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"An unexpected error occurred: {str(e)}")

    def pull_docker_image(self):
        try:
            specific_version = self.pull_version_entry.get().strip()
            result = self.manager.pull_docker_image(specific_version if specific_version else None)
            messagebox.showinfo("Success", result)
        except RuntimeError as e:
            messagebox.showerror("Docker Pull Error", str(e))
        except Exception as e:
            messagebox.showerror("Unexpected Error", f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    root.title("NT Server Build Manager")
    app = Application(master=root)
    app.mainloop()
