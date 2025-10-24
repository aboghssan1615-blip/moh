import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import json
import base64
import requests
import os
import re # NEW: Import the regular expression module
from datetime import datetime

class GitHubArticleEditorGUI:
    """
    Tkinter GUI to create, edit, and delete articles, with a simplified text editor.
    """

    def __init__(self, root):
        self.root = root
        self.root.title("GitHub Article Editor for mohhilat/articels")
        self.root.geometry("1100x800")

        self.articles = []
        self.current_slug = None
        self.local_image_path = None

        self.arabic_font = ("Tahoma", 12)

        config_frame = ttk.LabelFrame(root, text="GitHub Configuration")
        config_frame.pack(padx=10, pady=10, fill="x")

        ttk.Label(config_frame, text="GitHub Repo:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.repo_var = tk.StringVar(value="mohhilat/articels")
        self.repo_entry = ttk.Entry(config_frame, textvariable=self.repo_var, width=30)
        self.repo_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(config_frame, text="File Path:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.path_var = tk.StringVar(value="articles.json")
        self.path_entry = ttk.Entry(config_frame, textvariable=self.path_var, width=30)
        self.path_entry.grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        ttk.Label(config_frame, text="GitHub Token:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.token_var = tk.StringVar()
        self.token_entry = ttk.Entry(config_frame, textvariable=self.token_var, show="*", width=30)
        self.token_entry.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="ew")
        config_frame.columnconfigure(1, weight=1)
        config_frame.columnconfigure(3, weight=1)

        paned_window = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        paned_window.pack(expand=True, fill="both", padx=10, pady=5)

        list_frame = ttk.Frame(paned_window, width=300)
        paned_window.add(list_frame, weight=1)

        ttk.Label(list_frame, text="Articles", font=("", 12, "bold")).pack(pady=5)
        self.article_listbox = tk.Listbox(list_frame, exportselection=False, font=("Tahoma", 11))
        self.article_listbox.pack(expand=True, fill="both", padx=5, pady=5)
        self.article_listbox.bind("<<ListboxSelect>>", self.load_article_for_editing)

        editor_frame = ttk.Frame(paned_window)
        paned_window.add(editor_frame, weight=3)

        ttk.Label(editor_frame, text="Title:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.title_entry = ttk.Entry(editor_frame, width=80, justify='right', font=self.arabic_font)
        self.title_entry.grid(row=0, column=1, columnspan=2, padx=5, pady=5, sticky="ew")

        ttk.Label(editor_frame, text="Slug:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.slug_entry = ttk.Entry(editor_frame)
        self.slug_entry.grid(row=1, column=1, columnspan=2, padx=5, pady=5, sticky="ew")
        
        ttk.Label(editor_frame, text="Main Image Path:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.image_path_var = tk.StringVar()
        self.image_path_entry = ttk.Entry(editor_frame, textvariable=self.image_path_var)
        self.image_path_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        self.select_image_btn = ttk.Button(editor_frame, text="Select Image...", command=self.select_image)
        self.select_image_btn.grid(row=2, column=2, padx=5, pady=5, sticky="ew")

        # MODIFIED: Changed label to be more user-friendly
        ttk.Label(editor_frame, text="Article Body:").grid(row=3, column=0, columnspan=3, padx=5, pady=5, sticky="w")
        self.body_text = scrolledtext.ScrolledText(editor_frame, wrap=tk.WORD, height=15, font=self.arabic_font)
        self.body_text.grid(row=4, column=0, columnspan=3, padx=5, pady=5, sticky="nsew")
        
        self.body_text.tag_configure("rtl", justify='right')
        self.body_text.tag_add("rtl", "1.0", "end")

        editor_frame.rowconfigure(4, weight=1)
        editor_frame.columnconfigure(1, weight=1)

        bottom_frame = ttk.Frame(root)
        bottom_frame.pack(padx=10, pady=10, fill="x")

        button_frame = ttk.Frame(bottom_frame)
        button_frame.pack(fill="x")
        
        self.new_btn = ttk.Button(button_frame, text="New Article", command=self.clear_fields)
        self.new_btn.pack(side="left", padx=5)
        
        self.save_btn = ttk.Button(button_frame, text="Save", command=self.save_article)
        self.save_btn.pack(side="left", padx=5)

        self.delete_btn = ttk.Button(button_frame, text="Delete", command=self.delete_article)
        self.delete_btn.pack(side="left", padx=5)
        
        self.upload_btn = ttk.Button(button_frame, text="Upload to GitHub", command=self.upload_to_github)
        self.upload_btn.pack(side="right", padx=5)

        self.status_label = ttk.Label(bottom_frame, text="Load articles.json to begin.")
        self.status_label.pack(pady=5, fill="x")

        self.load_from_local_file()

    # --- NEW: Helper function to convert JSON body to plain text ---
    def convert_body_json_to_plain_text(self, body_json):
        if not isinstance(body_json, list):
            return ""
        
        paragraphs = []
        for block in body_json:
            if block.get('_type') == 'block' and 'children' in block:
                text_parts = [child.get('text', '') for child in block['children'] if child.get('_type') == 'span']
                paragraphs.append("".join(text_parts))
        
        # Join paragraphs with two newlines for readability
        return "\n\n".join(paragraphs)

    # --- NEW: Helper function to convert plain text back to JSON body ---
    def convert_plain_text_to_body_json(self, plain_text):
        # Split text into paragraphs based on blank lines
        paragraphs = [p.strip() for p in re.split(r'\n\s*\n', plain_text) if p.strip()]
        
        body_json = []
        for para in paragraphs:
            block = {
                "_type": "block",
                "style": "normal",
                "children": [
                    {
                        "_type": "span",
                        "text": para
                    }
                ]
            }
            body_json.append(block)
        return body_json

    def update_status(self, message, color="black"):
        self.status_label.config(text=message, foreground=color)
        self.root.update_idletasks()

    def load_from_local_file(self):
        try:
            with open("articles.json", "r", encoding="utf-8") as f:
                self.articles = json.load(f)
            self.refresh_article_list()
            self.update_status(f"Loaded {len(self.articles)} articles from local file.", "green")
        except (FileNotFoundError, json.JSONDecodeError):
            self.update_status("articles.json not found or is invalid. Ready for new articles.", "orange")

    def save_to_local_file(self):
        with open("articles.json", "w", encoding="utf-8") as f:
            json.dump(self.articles, f, indent=2, ensure_ascii=False)
        self.update_status("Saved changes to local articles.json.", "green")

    def refresh_article_list(self):
        self.article_listbox.delete(0, tk.END)
        for article in sorted(self.articles, key=lambda x: x.get('publishedAt'), reverse=True):
            self.article_listbox.insert(tk.END, f"{article.get('title', 'No Title')} ({article.get('slug', 'no-slug')})")

    def clear_fields(self):
        self.title_entry.delete(0, tk.END)
        self.slug_entry.delete(0, tk.END)
        self.body_text.delete('1.0', tk.END)
        self.image_path_var.set("")
        self.local_image_path = None
        self.current_slug = None
        self.article_listbox.selection_clear(0, tk.END)
        self.body_text.tag_add("rtl", "1.0", "end")
        self.update_status("Cleared fields. Ready for a new article.")

    def load_article_for_editing(self, event=None):
        selected_indices = self.article_listbox.curselection()
        if not selected_indices:
            return
        
        selected_title_slug = self.article_listbox.get(selected_indices[0])
        slug = selected_title_slug.split('(')[-1][:-1]
        
        article = next((a for a in self.articles if a.get('slug') == slug), None)
        if not article:
            return
        
        self.clear_fields()
        self.current_slug = slug
        self.title_entry.insert(0, article.get('title', ''))
        self.slug_entry.insert(0, article.get('slug', ''))
        self.image_path_var.set(article.get('mainImage', ''))
        
        # MODIFIED: Use the helper to show plain text
        body_json = article.get('body', [])
        plain_text_body = self.convert_body_json_to_plain_text(body_json)
        
        self.body_text.insert('1.0', plain_text_body)
        self.body_text.tag_add("rtl", "1.0", "end")

    def save_article(self):
        title = self.title_entry.get().strip()
        slug = self.slug_entry.get().strip()
        # MODIFIED: Get the plain text from the editor
        plain_text_body = self.body_text.get('1.0', tk.END).strip()
        image_path = self.image_path_var.get().strip()

        if not title or not slug:
            messagebox.showerror("Input Error", "Title and Slug are required.")
            return

        # MODIFIED: Convert the plain text back to the JSON structure
        body_json = self.convert_plain_text_to_body_json(plain_text_body)
        
        article_data = {
            "slug": slug,
            "title": title,
            "mainImage": image_path,
            "body": body_json,
            "publishedAt": datetime.utcnow().isoformat() + "Z"
        }

        if self.current_slug and self.current_slug != slug:
            messagebox.showinfo("Info", f"Slug changed. Saving as a new article.")
            self.articles.append(article_data)
        else:
            existing_article_index = next((i for i, a in enumerate(self.articles) if a.get('slug') == slug), -1)
            if existing_article_index != -1:
                article_data['publishedAt'] = self.articles[existing_article_index].get('publishedAt', article_data['publishedAt'])
                self.articles[existing_article_index] = article_data
            else:
                self.articles.append(article_data)
        
        self.current_slug = slug
        self.save_to_local_file()
        self.refresh_article_list()
        messagebox.showinfo("Success", f"Article '{title}' saved locally.")

    def delete_article(self):
        if not self.current_slug:
            messagebox.showwarning("Warning", "No article selected to delete.")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete article with slug '{self.current_slug}'?"):
            self.articles = [a for a in self.articles if a.get('slug') != self.current_slug]
            self.save_to_local_file()
            self.clear_fields()
            self.refresh_article_list()

    def select_image(self):
        file_path = filedialog.askopenfilename(
            title="Select an Article Image",
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.gif")]
        )
        if not file_path:
            return
        
        self.local_image_path = file_path
        filename = os.path.basename(file_path)
        repo_path = f"images/{filename}" 
        self.image_path_var.set(repo_path)
        self.update_status(f"Selected image: {filename}. Ready to be uploaded.", "blue")

    def _upload_file_to_github(self, file_content_bytes, repo_path, commit_message):
        repo = self.repo_var.get()
        token = self.token_var.get()
        url = f"https://api.github.com/repos/{repo}/contents/{repo_path}"
        headers = {"Authorization": f"token {token}"}
        response = requests.get(url, headers=headers)
        current_sha = response.json().get('sha') if response.ok else None
        base64_content = base64.b64encode(file_content_bytes).decode('utf-8')
        upload_data = {"message": commit_message, "content": base64_content}
        if current_sha:
            upload_data["sha"] = current_sha
        upload_response = requests.put(url, headers=headers, data=json.dumps(upload_data))
        upload_response.raise_for_status()
        
    def upload_to_github(self):
        repo = self.repo_var.get()
        path = self.path_var.get()
        token = self.token_var.get()
        if not repo or not path or not token:
            messagebox.showerror("Input Error", "Repo, Path, and Token are required.")
            return

        try:
            if self.local_image_path and self.image_path_var.get():
                self.update_status(f"Uploading image to {self.image_path_var.get()}...", "blue")
                with open(self.local_image_path, "rb") as f:
                    image_bytes = f.read()
                commit_msg = f"Add/update image {os.path.basename(self.local_image_path)}"
                self._upload_file_to_github(image_bytes, self.image_path_var.get(), commit_msg)
                self.update_status("Image upload successful!", "green")
                self.local_image_path = None
            
            self.update_status("Uploading articles.json...", "blue")
            self.save_to_local_file()
            with open(path, "rb") as f:
                json_bytes = f.read()
            commit_msg = "Update articles via Python GUI"
            self._upload_file_to_github(json_bytes, path, commit_msg)
            self.update_status("Upload successful for both image and JSON!", "green")
            messagebox.showinfo("Success", "Successfully uploaded changes to GitHub.")

        except requests.exceptions.RequestException as e:
            self.update_status(f"Upload failed: {e}", "red")
            messagebox.showerror("Upload Failed", f"An error occurred: {e}")
        except FileNotFoundError:
            self.update_status(f"File not found: {self.local_image_path}", "red")
            messagebox.showerror("Error", "Local image file not found.")
        except Exception as e:
            self.update_status(f"An unexpected error occurred: {e}", "red")
            messagebox.showerror("Error", f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = GitHubArticleEditorGUI(root)
    root.mainloop()